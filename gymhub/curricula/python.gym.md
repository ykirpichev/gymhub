---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Learn Python by writing it, from your first script to typed code, binary files, SQL, concurrency and performance. Every lesson starts with a problem, explains the idea in small steps and ends with a program you can run. A coding lab follows, with realistic input, edge cases and sizes that slow solutions fail. You don't need to know another language. The labs run on Python 3.10 or newer. Chapters 1 to 10 are the Core part: the language, testing, the standard library and a first project of your own. Chapters 11 to 18 are the Professional part: algorithms, data formats, databases, concurrency, performance and two larger projects, a log analyzer and a build tool.

- [The Python Tutorial](https://docs.python.org/3/tutorial/): The language, in order.
- [The Python Standard Library](https://docs.python.org/3/library/): Every module used here.
- [Python time complexity](https://wiki.python.org/moin/TimeComplexity): Costs of list, dict, set and deque operations.

# 1 · First program, numbers and functions
Core: What happens when a program runs: numbers, names, functions, conditions and a first loop.

## Your first Python program
id: py_first
minutes: 14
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

**Two parts.** Chapters 1 to 10 are the **Core** part. They give you what you need to write, test and repair your own programs, and they end with a project that you run on your own computer. Chapters 11 to 18 are the **Professional** part, for work on servers and larger systems. You can start with the chapter your work needs most. The projects in chapters 15 and 18 use ideas from several of them. So do chapter 14 before 15, and keep 18 for the end.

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

**Labs without a lesson.** Most labs come right after the lesson that prepares them. From chapter 3 on, you also find labs that begin with *Challenge*, *Repair*, *Refactor*, *Test* or *Review*. They mix what you've learned and don't say which tool to use, just like tasks at work. Come back to them after a week if they are hard at first.

**How to make it stick.** Reading a lesson feels like learning, but you remember what you had to work out yourself. GymHub has a tool for each step:

| When | Do this | Where |
|---|---|---|
| in a lesson, before you run a program | say what it will print, then compare | **Predict** in the scratchpad |
| in a lab, when you're stuck | open one hint, then try again. The first ones only ask a question | **Hints**, next to the problem |
| after you've solved a lab | solve it once more from the empty starter, without hints | **Start independent check** in Coach |
| on the following days | solve what Home suggests. Reviews come back after 1, 7 and 30 days | **Home** |

If your prediction was wrong, don't just read on. Change one line of the program and predict again, until you can explain the result.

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

The prompt forgets everything when you leave. So programs go into files. You write them in an **editor** for plain text. Word doesn't work, because it stores fonts and layout too. IDLE is a simple editor that comes with Python on Windows and macOS: choose *File > New File*, and run a program with F5. [VS Code](https://code.visualstudio.com/) is free and offers more.

Save this program as `area.py`. Press F5 in IDLE, or run it in the terminal as shown in the table:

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

**If the file doesn't start.** These three problems stop many people on the first day, and none of them is a mistake in the program:

| You see | Why, and what helps |
|---|---|
| `can't open file ... No such file or directory` | The terminal looks in another folder. Type `cd` and a space, drag the folder with your file onto the terminal window, press Enter and try again. |
| the same, but the folder is right | The editor saved the file as `area.py.txt`. Rename it to `area.py`. |
| `SyntaxError` right after you typed the line that runs the file | You typed it after `>>>`, where only Python code works. Leave with `exit()` first. |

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

The grader calls `solve` with different numbers, such as `solve(6, 4)`, and compares what it returns. So you don't have to ask for the numbers or print anything. Keep the `def` line, and replace `pass`, which means "do nothing", with your code.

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
| `7 / 2` | `3.5` | division with a fraction | always gives a `float`, a number with a point: `6 / 2` is `3.0` |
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

The three dots `...` come from Python. They mean that the function isn't finished and more lines may follow. Indent each line with four spaces, unless Python has done it for you. An empty line ends the function.

This works, but the port is 5432 nearly every time, and you have to write it at every call. If you forget it, Python stops with a `TypeError`. So give the port a **default**, a value that's used when the caller leaves it out:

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

## Add shipping to a bill
id: bill_shipping
difficulty: easy
minutes: 8
concepts: default arguments, lists, copies

An online shop has the prices of an order in a list, in cents. For the bill it needs a new list: the same prices, then the shipping, then the total of everything.

Shipping costs 500 cents, unless the caller says otherwise. So all three of these calls must work:

| Call | Returns |
|---|---|
| `solve([90, 40])` | `[90, 40, 500, 630]` |
| `solve([90, 40], 0)` | `[90, 40, 0, 130]` |
| `solve([90, 40], shipping=250)` | `[90, 40, 250, 380]` |

The shop still needs its own list. After the call, `prices` must be what it was before.

This time you also change the `def` line: the starter doesn't know the 500 yet.

### Hints
- What does the first call leave out, and what should Python use there? The second example in the lesson does the same for a port.
- Which ways of adding something to a list change it, and which give you a new one? The lesson *Names and objects* has a table for that.
- Build the list with the shipping first. What does `sum` tell you about that list?

### Starter
```python
def solve(prices, shipping):
    pass
```

### Solution
```python
def solve(prices, shipping=500):
    lines = prices + [shipping]
    return lines + [sum(lines)]
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(prices, call):
    shipping = 500 if call == "solve(prices)" else int(call.rstrip(")").replace("=", " ").split()[-1])
    return {"result": [*prices, shipping, sum(prices) + shipping], "prices afterwards": list(prices)}


def call(module, args):
    prices, how = args
    prices = list(prices)
    if how == "solve(prices)":
        result = module.solve(prices)
    else:
        shipping = int(how.rstrip(")").replace("=", " ").split()[-1])
        result = module.solve(prices, shipping=shipping) if "shipping=" in how else module.solve(prices, shipping)
    return {"result": result, "prices afterwards": prices}


def cases():
    rows = [
        ([90, 40], "solve(prices, 0)", "shipping by position"),
        ([90, 40], "solve(prices, shipping=250)", "shipping by name"),
        ([90, 40], "solve(prices)", "the default"),
        ([], "solve(prices)", "an empty order"),
        ([999], "solve(prices, 1)", "one price"),
        ([5, 5, 5], "solve(prices, shipping=0)", "equal prices, free shipping"),
    ]
    return [{"prices": p, "call": c, "_name": n} for p, c, n in rows]


def build():
    return Problem(slug="bill_shipping", title="Add shipping to a bill", difficulty="easy",
                   summary="default arguments, lists, copies", params=["prices", "call"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`shipping=500` in the `def` line is used whenever a call leaves the argument out. `prices + [shipping]` builds a new list, so the caller's list stays as it was:

```python
def solve(prices, shipping=500):
    lines = prices + [shipping]
    return lines + [sum(lines)]
```

The tempting version is `prices.append(shipping)`. It returns the right bill, and it also adds the shipping to the shop's own list. The next bill for the same order would then charge shipping twice. `lines = prices` doesn't help, because it's only a second name for the same list. `prices.copy()` does.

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

**A choice inside an expression.** If you only pick one of two values, there is a short form: `fee = 0 if items >= 4 else 500`. Read it as "0 if there are four or more, otherwise 500". Use it when it fits easily on one line.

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

`largest_unit` still has the contradiction that `show` avoids: for 59.96 it returns `"60 s"`, not `"1 min"`. In the next lab you need both ideas together.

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
| `s[::-1]` | `"a/ TEG"` | backwards: the third number is the step | |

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

Sometimes you know only in the middle of a pass whether to stop. Then programmers write `while True:`, a loop that never ends by itself, and leave it with `break` or `return`.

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

`rest, total, last = text, 0, 0` gives three names a value in one line: the first name gets the first value, and so on. Names in capitals, such as `TOKENS`, are normal names. They tell readers that the value is fixed and never changes while the program runs.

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

`max(best, inside)` is the larger of the two numbers. `max` and `min` accept single values as well as a list.

`from collections import defaultdict` fetches a tool that comes with Python but isn't loaded by itself. A `defaultdict(list)` is a dict that puts an empty list under a missing key the first time you use it. It replaces `setdefault` when you group a lot.

**The same idea with another state.** In the next lab you merge time spans that overlap. You sort them by their start, and the state is the span you're currently building. Each new span falls into one of these cases:

| Current span | New span | What to do |
|---|---|---|
| `[1, 5)` | `[4, 8)` overlaps | extend to `[1, 8)` |
| `[1, 5)` | `[5, 6)` touches | extend to `[1, 6)` |
| `[1, 9)` | `[2, 3)` lies inside | stays `[1, 9)` |
| `[1, 5)` | `[7, 8)` comes later | keep `[1, 5)`, start a new one |

The third case is the one people forget. Give it a test of its own.

To extend a span, you have to change it, and a tuple can't be changed. So keep each span as a list. With `spans = [[0, 1], [3, 5]]`:

| You write | You get |
|---|---|
| `spans[-1]` | `[3, 5]`, the last span |
| `spans[-1][1]` | `5`, the end of the last span |
| `spans[-1][1] = 8` | `spans` is now `[[0, 1], [3, 8]]` |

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

## Challenge: Find duplicate customers
id: duplicate_customers
difficulty: medium
minutes: 20
concepts: challenge, choose the method

**A challenge is different from the other labs.** It doesn't follow a lesson, and it doesn't tell you which tool to use. Choosing is the exercise. Everything you need was in the chapters so far.

A shop has merged the customer lists of two branches, and now some people are in it twice. Two entries belong to the same person if they have the same e-mail address. Upper and lower case don't matter in an address, and neither do spaces around it.

`customers` is a list of `[number, email]`. Return a list with one entry per person who is in the list **more than once**: the list of that person's numbers, in the order in which they appear. The persons are in the order of their first entry.

Some customers gave no address. Their `email` is empty or has only spaces. They may be different people, so never report them.

`[[7, "ann@x.org"], [3, "bob@x.org"], [9, " Ann@X.org"], [4, ""], [5, ""]]` gives `[[7, 9]]`.

The list can have 200 000 entries.

### Hints
- Solve the example on paper. What did you have to remember about the entries you had already seen?
- What would you call "the same" about two entries? Can you compute that from one entry alone, without looking at the others?
- Your result needs two kinds of order. Which container keeps the order in which things were added?
- Try an entry that appears three times, and two entries without an address.

### Starter
```python
def solve(customers):
    pass
```

### Solution
```python
def solve(customers):
    numbers_by_email = {}
    for number, email in customers:
        email = email.strip().lower()
        if email != "":
            numbers_by_email.setdefault(email, []).append(number)
    return [numbers for numbers in numbers_by_email.values() if len(numbers) > 1]
```

### Files
```python file=problem.py
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=5):
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: does each entry look at all others?")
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


def reference(customers):
    order, groups = [], {}
    for number, email in customers:
        key = email.strip().lower()
        if not key:
            continue
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(number)
    return [groups[key] for key in order if len(groups[key]) >= 2]


def big(seed, n=200_000):
    rng = random.Random(seed)
    return {"customers": [[i, rng.choice(["", " "]) + rng.choice(["User", "user"]) + f"{rng.randrange(n)}@x.org"] for i in range(n)]}


def call(module, args):
    return _limited(lambda: module.solve(*args))


def cases():
    rows = [
        [[7, "ann@x.org"], [3, "bob@x.org"], [9, " Ann@X.org"], [4, ""], [5, ""]],
        [],
        [[1, "a@x.org"]],
        [[1, "b@x.org"], [2, "a@x.org"], [3, "a@x.org"], [4, "b@x.org"], [5, "a@x.org"]],
        [[1, " "], [2, ""], [3, "  "]],
        [[5, "z@x.org"], [5, "Z@x.org"]],
        [[2, "a@x.org"], [1, "a@x.org"]],
    ]
    return [{"customers": r} for r in rows] + [{**big(3), "_name": "200k customers"}]


def build():
    return Problem(slug="duplicate_customers", title="Challenge: Find duplicate customers", difficulty="medium",
                   summary="challenge, choose the method", params=["customers"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 1500})
```

### Editorial
This is a grouping problem. The key is the cleaned address, and a dict keeps its keys in the order in which they were added, which is the order the result needs.

The tempting other way compares each entry with each later one. It's correct, and it takes 20 billion comparisons for 200 000 entries.

Cleaning the address once, at the start of the loop, means that the empty check and the grouping can't disagree about what "empty" is.

```python
def solve(customers):
    numbers_by_email = {}
    for number, email in customers:
        email = email.strip().lower()
        if email != "":
            numbers_by_email.setdefault(email, []).append(number)
    return [numbers for numbers in numbers_by_email.values() if len(numbers) > 1]
```

## Repair: The invoice that crashes
id: repair_invoice
difficulty: easy
minutes: 12
concepts: existing code, traceback, debugging

From here on, some labs give you code that someone else wrote. Read it before you change anything, and change only what's wrong.

`solve(prices, order)` should return the total of an order. `order` is a list of `[name, amount]`, and `prices` is a dict. This is what it should do:

- Add up price times amount.
- An unknown product costs nothing here, and its name goes into a list of unknown names, in the order of the order.
- From 10 pieces of the **same line** on, that line is 10 percent cheaper, rounded down to whole cents.
- Return `[total, unknown]`. `order` and `prices` stay as they were.

It worked for months. Then this arrived:

```text
Traceback (most recent call last):
  File "shop.py", line 31, in <module>
    print(solve(prices, order))
  File "shop.py", line 6, in solve
    cost = prices[name] * amount
KeyError: 'rice'
```

A colleague adds: "And with exactly 10 pieces, customers say the discount is missing." Repair both, and look for a third problem that nobody has reported yet.

### Hints
- Read the traceback from the bottom. Which line fails, and for which input? Why does the check for unknown names not help?
- For the second report, which amounts should get the discount? Compare that sentence with the condition, word by word.
- For the third one, call the function and look at your `order` afterwards.

### Starter
```python
def solve(prices, order):
    total = 0
    unknown = []
    order.sort()
    for name, amount in order:
        cost = prices[name] * amount
        if name not in prices:
            unknown.append(name)
            continue
        if amount > 10:
            cost = cost * 90 // 100
        total += cost
    return [total, unknown]
```

### Solution
```python
def solve(prices, order):
    total = 0
    unknown = []
    for name, amount in order:
        if name not in prices:
            unknown.append(name)
            continue
        cost = prices[name] * amount
        if amount >= 10:
            cost = cost * 90 // 100
        total += cost
    return [total, unknown]
```

### Files
```python file=problem.py
import copy

from gymkit.spec import Problem


def reference(prices, order):
    total = sum(prices[n] * a * (90 if a >= 10 else 100) // 100 for n, a in order if n in prices)
    return {"result": [total, [n for n, _ in order if n not in prices]], "order afterwards": order}


def call(module, args):
    prices, order = copy.deepcopy(args)
    return {"result": module.solve(prices, order), "order afterwards": order}


def cases():
    rows = [
        ({"tea": 300}, [["tea", 2]], "the simple case"),
        ({"tea": 300}, [["rice", 1], ["tea", 1]], "unknown product"),
        ({"tea": 300}, [["tea", 9], ["tea", 10], ["tea", 11]], "around the discount"),
        ({"a": 5, "b": 7}, [["b", 1], ["a", 1]], "order stays as it was"),
        ({"a": 5}, [["z", 1], ["a", 1], ["y", 2], ["z", 3]], "unknown names in order"),
        ({"a": 0}, [["a", 3]], "free product"),
        ({"a": 33}, [["a", 13]], "rounding down"),
        ({}, [], "empty order"),
    ]
    return [{"prices": p, "order": o, "_name": n} for p, o, n in rows]


def build():
    return Problem(slug="repair_invoice", title="Repair: The invoice that crashes", difficulty="easy",
                   summary="existing code, traceback, debugging", params=["prices", "order"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
| Problem | Cause | Repair |
|---|---|---|
| `KeyError: 'rice'` | the price is looked up before the check | check first, then look up |
| no discount for 10 pieces | "from 10 on" includes 10 | `>=` |
| the caller's list is sorted afterwards | `order.sort()` changes the list that was passed in | remove it: nothing here needs a sorted order |

The third problem gives no error and no wrong total. It hurts somebody else later, who wonders why their order has another order. Look for such changes to parameters whenever you review code.

```python
def solve(prices, order):
    total = 0
    unknown = []
    for name, amount in order:
        if name not in prices:
            unknown.append(name)
            continue
        cost = prices[name] * amount
        if amount >= 10:
            cost = cost * 90 // 100
        total += cost
    return [total, unknown]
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
> - work through nested data of any depth (lab *Add up nested folders*)
> - add behavior to a function without changing it (labs *Write your first decorator* and *Write a retry decorator*)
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

## Functions that call themselves
id: py_self_call
minutes: 11
summary: Handle one level of nested data, and let the same function handle what's inside.
concepts: recursion, nested data, base case, isinstance

A folder contains files, and it can contain other folders, which contain files and folders again. You want to know how much space it takes. Write the folder as a list: a number is the size of a file, and a list is a folder inside.

```text
[10, [30, 5]]        a file of 10, and a folder with files of 30 and 5
```

One loop adds up the files. For the folders inside you need a loop in the loop, and for the folders inside those another one. How many loops do you write if you don't know how deep it goes?

Look at the task again: "add up a folder" contains the smaller task "add up a folder". And for that you already have a function, the one you're writing. A function may call **itself**:

```pycon
>>> def total(folder):
...     result = 0
...     for item in folder:
...         if isinstance(item, list):
...             result += total(item)
...         else:
...             result += item
...     return result
>>> total([10, [30, 5]])
45
>>> total([10, [30, [1, 1], 5], []])
47
```

`isinstance(item, list)` asks: is `item` a list? This way of solving a problem is called **recursion**. Follow the first call:

| Call | What happens | Returns |
|---|---|---|
| `total([10, [30, 5]])` | adds 10, meets a list, calls `total([30, 5])` and waits | |
| `total([30, 5])` | adds 30 and 5 | 35 |
| `total([10, [30, 5]])` | goes on with 10 + 35 | 45 |

The two calls don't disturb each other. Each call has its own `folder`, `item` and `result`, as you know from chapter 1.

A recursive function needs two things:

| It needs | Here | If it's missing |
|---|---|---|
| a case that it can answer without calling itself, the **base case** | a folder without folders inside | the calls never end; Python stops them after about 1000 with a `RecursionError` |
| a call with something **smaller** | `total(item)`, a part of `folder` | the same |

When you write one, don't follow all levels in your head. Assume that the call for the smaller part already gives the right answer. Then ask only what to do with it.

**Telling the inner call where it is.** Results come up through `return`. Information goes down as an argument. This program prints a menu with its submenus, and each level is indented by two more spaces:

```python
def outline(entries, depth=0):
    lines = []
    for name, children in entries:
        lines.append("  " * depth + name)       # "  " * 2 is four spaces
        lines.extend(outline(children, depth + 1))   # the same job, one level deeper
    return lines


menu = [("File", [("Open", []), ("Export", [("PDF", []), ("PNG", [])])]), ("Help", [])]
assert outline([]) == []                        # the base case: nothing to do
assert outline(menu) == ["File", "  Open", "  Export", "    PDF", "    PNG", "Help"]
print(len(outline(menu)), "lines")
```

The program prints `6 lines`.

The first call uses the default `depth=0`, so nobody outside has to know about it.

| Your data | Use |
|---|---|
| a flat row of items | a loop |
| parts that contain parts of the same kind: folders, menus, comments with replies | recursion |

Chapter 12 uses recursion on larger data.

## Add up nested folders
id: folder_usage
difficulty: easy
minutes: 12
concepts: recursion, dicts, isinstance

A folder is a dict. Each key is a name. The value is either a whole number, the size of a file, or another dict, a folder inside.

Return a list of two numbers for the whole folder, with everything inside at any depth: how many **files** there are, and how many bytes they have together. Folders themselves don't count as files.

`{"a.txt": 10, "img": {"b.png": 30, "c.png": 5}}` gives `[3, 45]`, and `{"empty": {}}` gives `[0, 0]`.

A file can have the size 0, and it counts as a file. `folder` must stay as it was.

### Hints
- What are the two kinds of value, and which question tells them apart?
- Your function returns two numbers. What do you get back if you call it for a folder inside, and what do you do with each of the two?
- `inner_files, inner_bytes = solve(value)` gives both numbers a name.

### Starter
```python
def solve(folder):
    pass
```

### Solution
```python
def solve(folder):
    files = 0
    size = 0
    for value in folder.values():
        if isinstance(value, dict):
            inner_files, inner_size = solve(value)
            files += inner_files
            size += inner_size
        else:
            files += 1
            size += value
    return [files, size]
```

### Files
```python file=problem.py
import copy

from gymkit.spec import Problem


def walk(folder):
    todo, sizes = [folder], []
    while todo:
        for value in todo.pop().values():
            if isinstance(value, dict):
                todo.append(value)
            else:
                sizes.append(value)
    return [len(sizes), sum(sizes)]


def reference(folder):
    return {"result": walk(folder), "folder afterwards": folder}


def call(module, args):
    folder = copy.deepcopy(args[0])
    return {"result": module.solve(folder), "folder afterwards": folder}


def chain(depth):
    folder = {"last": 1}
    for i in range(depth):
        folder = {"f": i, "inner": folder}
    return folder


def cases():
    rows = [
        ({"a.txt": 10, "img": {"b.png": 30, "c.png": 5}}, "one folder inside"),
        ({"empty": {}}, "an empty folder inside"),
        ({}, "nothing at all"),
        ({"a": 7}, "one file"),
        ({"a": 0, "b": {"c": 0}}, "files of size 0"),
        ({"x": {"y": {"z": {"f": 4}}, "g": 5}, "h": 6}, "three levels"),
        ({"one": {"f": 1}, "two": {"f": 2}, "three": {"f": 3}}, "neighbors with the same names"),
        (chain(100), "100 levels"),
    ]
    return [{"folder": f, "_name": n} for f, n in rows]


def build():
    return Problem(slug="folder_usage", title="Add up nested folders", difficulty="easy",
                   summary="recursion, dicts, isinstance", params=["folder"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
A file is answered at once: one more file, and its size. For a folder inside, the function calls itself and adds both numbers of the answer to its own:

```python
def solve(folder):
    files = 0
    size = 0
    for value in folder.values():
        if isinstance(value, dict):
            inner_files, inner_size = solve(value)
            files += inner_files
            size += inner_size
        else:
            files += 1
            size += value
    return [files, size]
```

The base case hides in the loop. A folder without folders inside never reaches the recursive call, and an empty one returns `[0, 0]`.

If your result is too small, you probably called `solve(value)` and didn't use what it returned. The inner call has its own `files` and `size`, so its work is lost unless you add it.

`if value:` instead of `isinstance` goes wrong for a file of size 0 and for an empty folder: both count as false.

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

## Write your first decorator
id: skip_missing
difficulty: easy
minutes: 10
concepts: decorators, args, kwargs, functools.wraps

A weather station sends temperatures, and sometimes a value is missing: it arrives as `None`. Functions such as `to_fahrenheit(celsius)` then stop with a `TypeError`. Checking for `None` at the top of each function would work, but there are thirty of them.

Write the decorator `skip_missing(fn)`. The decorated function

- returns `None` **without calling** the original, if at least one of its arguments is `None`, whether it was passed by position or by name,
- otherwise calls the original with the same arguments and returns its result,
- keeps the `__name__` and `__doc__` of the original.

```text
@skip_missing
def to_fahrenheit(celsius, digits=1):
    return round(celsius * 9 / 5 + 32, digits)

to_fahrenheit(20)                  68.0
to_fahrenheit(None)                None
to_fahrenheit(20, digits=None)     None
```

`0`, `""` and `False` are values like any other. Only `None` is missing.

### Hints
- Take `counted` from the lesson and remove everything about counting. What is left does nothing extra, and that's your start.
- Inside the wrapper, where do you find the arguments passed by position, and where the named ones? One of the two is a dict. What do you want from it?
- If a temperature of 0 disappears, look at your condition. Does it ask "is it `None`?" or "does it count as false?"

### Starter
```python
def skip_missing(fn):
    return fn
```

### Solution
```python
import functools


def skip_missing(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        for value in [*args, *kwargs.values()]:
            if value is None:
                return None
        return fn(*args, **kwargs)
    return wrapper
```

### Files
```python file=problem.py
from gymkit.spec import Problem

DOC = "Add up what arrives."


def answer(args, kwargs):
    return [*args, *(v for _, v in sorted(kwargs.items()))]


def reference(calls):
    out = []
    for args, kwargs in calls:
        missing = None in [*args, *kwargs.values()]
        out.append({"returns": None if missing else answer(args, kwargs), "original called": 0 if missing else 1})
    return {"calls": out, "__name__": "collect", "__doc__": DOC}


def call(module, args):
    count = [0]

    def collect(*values, **named):
        count[0] += 1
        return answer(values, named)

    collect.__doc__ = DOC
    wrapped = module.skip_missing(collect)
    out = []
    for values, named in args[0]:
        before = count[0]
        out.append({"returns": wrapped(*values, **named), "original called": count[0] - before})
    return {"calls": out, "__name__": wrapped.__name__, "__doc__": wrapped.__doc__}


def cases():
    rows = [
        ([[[20], {}]], "nothing missing"),
        ([[[None], {}]], "missing by position"),
        ([[[20], {"digits": None}]], "missing by name"),
        ([[[20], {"digits": 2}]], "by position and by name"),
        ([[[1, 2, None], {}], [[1, 2, 3], {}]], "the last of three, then a complete call"),
        ([[[0], {}], [[""], {}], [[False], {"x": 0}]], "values that count as false"),
        ([[[], {}]], "no arguments"),
        ([[[[None]], {}]], "a list with None inside isn't missing"),
    ]
    return [{"calls": c, "_name": n} for c, n in rows]


def build():
    return Problem(slug="skip_missing", title="Write your first decorator", difficulty="easy",
                   summary="decorators, args, kwargs, functools.wraps", params=["calls"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The wrapper looks at the arguments first, and calls the original only if they are complete:

```python
import functools


def skip_missing(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        for value in [*args, *kwargs.values()]:
            if value is None:
                return None
        return fn(*args, **kwargs)
    return wrapper
```

`[*args, *kwargs.values()]` puts all values into one list. Two loops, one over `args` and one over `kwargs.values()`, are just as good. `None in args` is a shorter question for the same thing.

| Mistake | What you see |
|---|---|
| `if not value:` | 0 degrees disappears |
| looking only at `args` | `digits=None` reaches the original |
| `fn(*args, **kwargs)` without `return` | every call gives `None` |
| no `functools.wraps` | the name is `wrapper` |

This decorator has no settings. The next lesson adds them.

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

(The `...` stands for the body, which doesn't matter here.) The tests decorate functions that fail a certain number of times. They check the result, how often the function was called, and its name.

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

## Challenge: Build an event bus
id: event_bus
difficulty: medium
minutes: 25
concepts: challenge, choose the method

When a customer places an order, the program should send an e-mail, reduce the stock and tell the warehouse. The order code shouldn't know all these parts. Instead, it announces "an order was placed", and whoever is interested reacts.

Write `make_bus()`. It returns two functions, `subscribe` and `publish`:

- `subscribe(handler)` registers a function that takes one argument. It returns a function without arguments, `cancel`. After `cancel()`, this registration is gone. Calling `cancel()` again does nothing.
- `publish(message)` calls each registered handler with the message, in the order of registration. It returns how many of them finished without an exception. If a handler raises an `Exception`, the others are called anyway.
- The same handler can be registered twice. Then it's called twice, and each `cancel` removes only its own registration.
- A handler may call `subscribe` or a `cancel` while a message is being published. That has no effect on the current message, only on later ones.
- Two buses have nothing to do with each other.

```text
subscribe, publish = make_bus()
cancel = subscribe(send_mail)
publish("order 17")      # calls send_mail("order 17") and returns 1
cancel()
publish("order 18")      # returns 0
```

### Hints
- Where can two functions keep something that both of them use, but nobody else?
- What does `cancel` have to know, to remove *its* registration and not another one of the same handler?
- Imagine a list with three handlers, and the first one cancels itself while you go through the list. Which one do you skip?

### Starter
```python
def make_bus():
    def subscribe(handler):
        pass

    def publish(message):
        pass

    return subscribe, publish
```

### Solution
```python
def make_bus():
    handlers = {}                               # registration number -> handler
    last_number = 0

    def subscribe(handler):
        nonlocal last_number
        last_number += 1
        number = last_number
        handlers[number] = handler

        def cancel():
            handlers.pop(number, None)

        return cancel

    def publish(message):
        succeeded = 0
        for handler in list(handlers.values()):   # a copy: handlers may change the dict
            try:
                handler(message)
            except Exception:
                continue
            succeeded += 1
        return succeeded

    return subscribe, publish
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def model_bus():
    entries = []

    def subscribe(handler):
        entry = [handler]
        entries.append(entry)

        def cancel():
            entries[:] = [e for e in entries if e is not entry]
        return cancel

    def publish(message):
        ok = 0
        for (handler,) in tuple(entries):
            try:
                handler(message)
                ok += 1
            except Exception:
                pass
        return ok
    return subscribe, publish


def drive(make_bus, ops):
    buses, cancels, log = {}, {}, []

    def handler(name, action=None, bus=None):
        def run(message):
            log.append(f"{name}:{message}")
            if action == "fail":
                raise RuntimeError(name)
            if action == "cancel":
                cancels[name]()
            if action == "add":
                buses[bus][0](handler(name + "+"))
        return run

    shared = {}
    for op, bus, *rest in ops:
        if bus not in buses:
            buses[bus] = make_bus()
        subscribe, publish = buses[bus]
        if op == "sub":
            name, action = rest[0], rest[1] if len(rest) > 1 else None
            cancels[name] = subscribe(handler(name, action, bus))
        elif op == "same":                      # the same function object, registered under another name
            shared.setdefault(rest[1], handler(rest[1]))
            cancels[rest[0]] = subscribe(shared[rest[1]])
        elif op == "cancel":
            cancels[rest[0]]()
        else:
            log.append(["returned", publish(rest[0])])
    return log


def reference(ops):
    return drive(model_bus, ops)


def call(module, args):
    return drive(module.make_bus, args[0])


def cases():
    rows = [
        ([["pub", "x", 1], ["sub", "x", "a"], ["sub", "x", "b"], ["pub", "x", 2]], "order of registration"),
        ([["sub", "x", "a"], ["sub", "x", "b"], ["cancel", "x", "a"], ["pub", "x", 1], ["cancel", "x", "a"], ["pub", "x", 2]], "cancel twice"),
        ([["sub", "x", "a", "fail"], ["sub", "x", "b"], ["pub", "x", 1]], "a handler fails"),
        ([["same", "x", "one", "h"], ["sub", "x", "m"], ["same", "x", "two", "h"], ["cancel", "x", "two"], ["pub", "x", 1], ["cancel", "x", "two"], ["pub", "x", 2]], "the same handler twice"),
        ([["sub", "x", "a", "cancel"], ["sub", "x", "b"], ["sub", "x", "c"], ["pub", "x", 1], ["pub", "x", 2]], "cancel while publishing"),
        ([["sub", "x", "a", "add"], ["pub", "x", 1], ["pub", "x", 2]], "subscribe while publishing"),
        ([["sub", "x", "a"], ["sub", "y", "b"], ["pub", "x", 1], ["pub", "y", 2]], "two buses"),
    ]
    return [{"ops": o, "_name": n} for o, n in rows]


def build():
    return Problem(slug="event_bus", title="Challenge: Build an event bus", difficulty="medium",
                   summary="challenge, choose the method", params=["ops"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`subscribe` and `publish` are two closures over the same variables. Nobody outside can reach the handlers.

Each registration needs an identity of its own. A counter gives each one a number, and `cancel` remembers that number. If `cancel` called `handlers.remove(handler)` on a list, the second registration of the same handler would remove the first one.

`publish` goes through a copy. Otherwise a handler that cancels itself makes a list skip the next handler, and a dict raises a `RuntimeError`.

```python
def make_bus():
    handlers = {}                               # registration number -> handler
    last_number = 0

    def subscribe(handler):
        nonlocal last_number
        last_number += 1
        number = last_number
        handlers[number] = handler

        def cancel():
            handlers.pop(number, None)

        return cancel

    def publish(message):
        succeeded = 0
        for handler in list(handlers.values()):   # a copy: handlers may change the dict
            try:
                handler(message)
            except Exception:
                continue
            succeeded += 1
        return succeeded

    return subscribe, publish
```

## Refactor: One function that does everything
id: refactor_shipping
difficulty: medium
minutes: 25
concepts: existing code, readable code, functions

This function calculates shipping costs, and it's correct. But the next change will be a problem: a fourth zone has to be added, and the same formula is written three times. Before you add something, you make the code ready for it. Changing code without changing what it does is called **refactoring**.

Rewrite it so that

1. `solve(parcels)` still returns exactly the same for every input,
2. the zones and their numbers are **data**, in one dict at the top of the file, and
3. no function has more than 12 lines, and nothing is nested more than 2 levels deep inside a function (an `if` inside a `for` is 2 levels).

The tests check the results, and they also read your code for the third rule. They tell you which function is too long or too deep.

What the function does: each parcel is `[zone, grams, express]`. The price is a base price plus an amount for each **started** kilogram. Express costs half as much again, rounded down. An unknown zone, or a weight of 0 or less, gives `None`.

### Hints
- What is the same in the three branches, and what differs? Whatever differs belongs into the table.
- `return` early for the invalid cases. How many levels does that save?
- Write a function for the price of **one** parcel. What is left for `solve`?
- Change one thing at a time, and run the tests after each step. That's what makes refactoring safe.

### Starter
```python
def solve(parcels):
    r = []
    for p in parcels:
        if p[0] == "city":
            if p[1] > 0:
                k = p[1] // 1000
                if p[1] % 1000 != 0:
                    k = k + 1
                x = 300 + 50 * k
                if p[2]:
                    x = x + x // 2
                r.append(x)
            else:
                r.append(None)
        elif p[0] == "country":
            if p[1] > 0:
                k = p[1] // 1000
                if p[1] % 1000 != 0:
                    k = k + 1
                x = 450 + 80 * k
                if p[2]:
                    x = x + x // 2
                r.append(x)
            else:
                r.append(None)
        elif p[0] == "abroad":
            if p[1] > 0:
                k = p[1] // 1000
                if p[1] % 1000 != 0:
                    k = k + 1
                x = 999 + 210 * k
                if p[2]:
                    x = x + x // 2
                r.append(x)
            else:
                r.append(None)
        else:
            r.append(None)
    return r
```

### Solution
```python
ZONES = {                                       # zone: (base price, price per started kg), in cents
    "city": (300, 50),
    "country": (450, 80),
    "abroad": (999, 210),
}


def started_kilograms(grams):
    return (grams + 999) // 1000


def parcel_price(zone, grams, express):
    if zone not in ZONES or grams <= 0:
        return None
    base, per_kilogram = ZONES[zone]
    price = base + per_kilogram * started_kilograms(grams)
    if express:
        price += price // 2
    return price


def solve(parcels):
    return [parcel_price(zone, grams, express) for zone, grams, express in parcels]
```

### Files
```python file=problem.py
import ast
import inspect

from gymkit.spec import Problem

RATES = {"city": (300, 50), "country": (450, 80), "abroad": (999, 210)}
BLOCKS = (ast.If, ast.For, ast.While, ast.With, ast.Try)


def price(zone, grams, express):
    if zone not in RATES or grams <= 0:
        return None
    base, rate = RATES[zone]
    cost = base - rate * (-grams // 1000)
    return cost + cost // 2 if express else cost


def depth(node, inside=0):
    deepest = inside
    for field, value in ast.iter_fields(node):
        for child in value if isinstance(value, list) else [value]:
            if not isinstance(child, ast.AST) or isinstance(child, ast.FunctionDef):
                continue
            is_elif = isinstance(node, ast.If) and field == "orelse" and len(value) == 1 and isinstance(child, ast.If)
            deepest = max(deepest, depth(child, inside + (isinstance(child, BLOCKS) and not is_elif)))
    return deepest


def complaints(source):
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef):
            lines = node.end_lineno - node.lineno + 1
            if lines > 12:
                found.append(f"{node.name} has {lines} lines, the limit is 12")
            if depth(node) > 2:
                found.append(f"{node.name} is nested {depth(node)} levels deep, the limit is 2")
    return found


def reference(parcels, look_at_code):
    return [] if look_at_code else [price(*p) for p in parcels]


def call(module, args):
    parcels, look_at_code = args
    if look_at_code:
        return complaints(inspect.getsource(module))
    return module.solve(parcels)


def cases():
    edges = [[z, g, e] for z in ("city", "country", "abroad") for g in (1, 999, 1000, 1001, 2500) for e in (False, True)]
    rows = [
        ([["city", 500, False]], "one parcel"),
        (edges, "every zone around a kilogram"),
        ([["moon", 500, False], ["city", 0, True], ["abroad", -5, False]], "invalid parcels"),
        ([], "no parcels"),
    ]
    return [{"parcels": p, "look_at_code": False, "_name": n} for p, n in rows] + [
        {"parcels": [], "look_at_code": True, "_name": "short functions, at most 2 levels"}]


def build():
    return Problem(slug="refactor_shipping", title="Refactor: One function that does everything", difficulty="medium",
                   summary="existing code, readable code, functions", params=["parcels", "look_at_code"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
| Before | After | Why it helps |
|---|---|---|
| three copies of the formula | one function | a bug is repaired once |
| numbers inside the branches | one table, `ZONES` | a new zone is one line |
| `p[1]`, `k`, `x` | `grams`, `price` | you read what it means |
| `else: r.append(None)` far below | an early `return None` | the special cases are done first |

`(grams + 999) // 1000` rounds up. The original did the same in three lines, and that's fine too. The small function `started_kilograms` is there for its **name**: it says what the calculation is for.

Shorter isn't the goal. If you squeeze everything into one line, the next reader has to unpack it again.

```python
ZONES = {                                       # zone: (base price, price per started kg), in cents
    "city": (300, 50),
    "country": (450, 80),
    "abroad": (999, 210),
}


def started_kilograms(grams):
    return (grams + 999) // 1000


def parcel_price(zone, grams, express):
    if zone not in ZONES or grams <= 0:
        return None
    base, per_kilogram = ZONES[zone]
    price = base + per_kilogram * started_kilograms(grams)
    if express:
        price += price // 2
    return price


def solve(parcels):
    return [parcel_price(zone, grams, express) for zone, grams, express in parcels]
```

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
> - name a rule about your data and never break it (labs *Write your first class* and *Lease pool connections*)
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

`self` is the first parameter of each method, and Python fills it in: `d.add(30)` means `Download.add(d, 30)`.

Each instance has its own attributes. All instances share the methods. Inside a method you reach both only through `self`: `self.size` for a value, and `self.add(5)` to call another method of the same object.

Most first classes fail with one of these messages:

| Message | You forgot |
|---|---|
| `add() takes 1 positional argument but 2 were given` | `self` in the `def` line |
| `NameError: name 'received' is not defined` | `self.` in front of the name |
| `'Download' object has no attribute 'received'` | to set it in `__init__`, or there's a typo |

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

## Write your first class
id: disk_quota
difficulty: easy
minutes: 12
concepts: classes, methods, property, exceptions

Each user of a server may store a limited amount of data, their **quota**. Write `class Quota`, which keeps count for one user and never lets the rule be broken: the used space is at least 0 and at most the limit.

| You write | Effect |
|---|---|
| `q = Quota(100)` | a new object with a limit of 100 bytes, and nothing used |
| `q.use(n)` | `n` more bytes are used |
| `q.release(n)` | `n` bytes are free again |
| `q.free` | read without parentheses: how many bytes are left |
| `repr(q)` | the text `Quota(30/100)`, if 30 of 100 bytes are used |

If a call would break the rule, or if `n` is negative, `use` and `release` raise a `ValueError` and change nothing. Using exactly the rest is allowed, and so is `n = 0`.

### Hints
- What does an object have to remember between two calls? Give it these values in `__init__`.
- Compare with `Download` in the lesson. Which of its methods does almost the same as `use`? In which order does it check and change?
- For `release`, write down which `n` would break the rule. There are two kinds.
- A `NameError` inside a method often means that `self.` is missing in front of a name.

### Starter
```python
class Quota:
    def __init__(self, limit):
        self.limit = limit

    def use(self, n):
        pass

    def release(self, n):
        pass
```

### Solution
```python
class Quota:
    def __init__(self, limit):
        self.limit = limit
        self._used = 0

    def use(self, n):
        if n < 0 or n > self.free:
            raise ValueError(f"can't use {n} bytes of {self!r}")
        self._used += n

    def release(self, n):
        if n < 0 or n > self._used:
            raise ValueError(f"can't release {n} bytes of {self!r}")
        self._used -= n

    @property
    def free(self):
        return self.limit - self._used

    def __repr__(self):
        return f"Quota({self._used}/{self.limit})"
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(limits, steps):
    used, out = [0] * len(limits), []
    for user, method, n in steps:
        after = used[user] + (n if method == "use" else -n)
        ok = n >= 0 and 0 <= after <= limits[user]
        if ok:
            used[user] = after
        out.append(["ok" if ok else "ValueError", limits[user] - used[user], f"Quota({used[user]}/{limits[user]})"])
    return {"at the start": list(limits), "after each step": out}


def call(module, args):
    limits, steps = args
    quotas = [module.Quota(limit) for limit in limits]
    start, out = [q.free for q in quotas], []
    for user, method, n in steps:
        q = quotas[user]
        try:
            getattr(q, method)(n)
            outcome = "ok"
        except ValueError:
            outcome = "ValueError"
        out.append([outcome, q.free, repr(q)])
    return {"at the start": start, "after each step": out}


def cases():
    rows = [
        ([100], [[0, "use", 30]], "use some"),
        ([100], [[0, "use", 30], [0, "release", 10]], "use, then release"),
        ([100], [[0, "use", 100], [0, "use", 1]], "exactly full, then one more"),
        ([100], [[0, "use", 60], [0, "use", 41], [0, "use", 40]], "a refused call changes nothing"),
        ([100], [[0, "use", 5], [0, "release", 6], [0, "release", 5]], "release more than is used"),
        ([100], [[0, "use", 50], [0, "use", -10], [0, "release", -10]], "negative numbers"),
        ([10], [[0, "use", 0], [0, "release", 0]], "zero is allowed"),
        ([10, 20], [[0, "use", 4], [1, "use", 20], [0, "use", 6]], "two users"),
        ([0], [[0, "use", 1], [0, "use", 0]], "a limit of 0"),
    ]
    return [{"limits": limits, "steps": s, "_name": n} for limits, s, n in rows]


def build():
    return Problem(slug="disk_quota", title="Write your first class", difficulty="easy",
                   summary="classes, methods, property, exceptions", params=["limits", "steps"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The object remembers two numbers, the limit and what is used. What is free follows from them, so it's calculated and not stored:

```python
class Quota:
    def __init__(self, limit):
        self.limit = limit
        self._used = 0

    def use(self, n):
        if n < 0 or n > self.free:
            raise ValueError(f"can't use {n} bytes of {self!r}")
        self._used += n

    def release(self, n):
        if n < 0 or n > self._used:
            raise ValueError(f"can't release {n} bytes of {self!r}")
        self._used -= n

    @property
    def free(self):
        return self.limit - self._used

    def __repr__(self):
        return f"Quota({self._used}/{self.limit})"
```

Each method checks first and changes afterwards. If you add first and check later, a refused call leaves the wrong number behind.

`-10` is the sneaky case. Without the check, `use(-10)` would release 10 bytes, and `release(-10)` would use them, past the limit if you're unlucky.

If you store `free` as a second number, every method has to change both, and sooner or later one forgets. A property can't get out of date.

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

**What does `class State(Enum)` mean?** The class in parentheses is the one that the new class builds on. `State` can do everything that `Enum` can, and adds its own values. This is called **inheritance**. The most common use is an error of your own:

```pycon
>>> class SettingsError(ValueError):
...     pass
>>> try:
...     raise SettingsError("port is missing")
... except ValueError as e:
...     print(type(e).__name__, "-", e)
SettingsError - port is missing
```

The body is only `pass`, because nothing has to be added. The name alone tells the reader what went wrong. A `SettingsError` **is** a `ValueError`, so `except ValueError` catches it too. Python's own errors are built like that: `FileNotFoundError` is a kind of `OSError`, and almost all of them are a kind of `Exception`. Chapter 18 says when to use inheritance for more than that.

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

`@contextmanager` works for a method of a class too. It gets `self` first, as always, and you use it with `with store.locked():`.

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

## Challenge: Undo and redo in an editor
id: text_editor
difficulty: medium
minutes: 25
concepts: challenge, choose the method

Every text editor can undo your last steps, and redo them if you went back too far. Write a very small one, `class Editor`. The cursor is always at the end of the text.

| Call | Effect |
|---|---|
| `Editor()` | starts with an empty text |
| `type(text)` | adds the text at the end |
| `delete(n)` | removes the last `n` characters, or all if there are fewer |
| `undo()` | takes back the last change; returns `False` if there is nothing to take back, otherwise `True` |
| `redo()` | repeats the change that was taken back last; returns `False` if there is none, otherwise `True` |
| `text` | read without parentheses: the current text |

- After a new change, the changes you had taken back can't be repeated any more.
- A call that changes nothing, such as `type("")` or `delete(3)` on an empty text, isn't a step. It can't be undone, and it doesn't affect `redo`.
- A user may make 100 000 changes to a text of a million characters. Storing the whole text for each step needs far too much memory.

### Hints
- Write down what happens for: type `ab`, type `c`, undo, undo, redo, type `x`, redo. What must the editor remember at each point?
- What is the least you have to note about a `delete(2)`, so that you can take it back later?
- Both kinds of change can be written in the same form. Which two pieces of text describe any change at the end of a text?
- Undoing a change and repeating it need the same note. Where does it go after an `undo`?

### Starter
```python
class Editor:
    def __init__(self):
        pass

    def type(self, text):
        pass

    def delete(self, n):
        pass

    def undo(self):
        pass

    def redo(self):
        pass
```

### Solution
```python
class Editor:
    def __init__(self):
        self._text = []                         # single characters
        self._done = []                         # changes as (removed, added)
        self._undone = []

    @property
    def text(self):
        return "".join(self._text)

    def _replace_end(self, old, new):
        if old:
            del self._text[-len(old):]
        self._text.extend(new)

    def _change(self, removed, added):
        if not removed and not added:
            return
        self._replace_end(removed, added)
        self._done.append((removed, added))
        self._undone.clear()

    def type(self, text):
        self._change("", text)

    def delete(self, n):
        start = max(0, len(self._text) - n)
        self._change("".join(self._text[start:]), "")

    def undo(self):
        if not self._done:
            return False
        removed, added = self._done.pop()
        self._replace_end(added, removed)
        self._undone.append((removed, added))
        return True

    def redo(self):
        if not self._undone:
            return False
        removed, added = self._undone.pop()
        self._replace_end(removed, added)
        self._done.append((removed, added))
        return True
```

### Files
```python file=problem.py
import tracemalloc

from gymkit.spec import Problem


def reference(ops, big):
    if big:
        return ["ok", 1_000_000]
    states, position, out = [""], 0, []
    for op, *arg in ops:
        now = states[position]
        if op in ("type", "delete"):
            new = now + arg[0] if op == "type" else now[:max(0, len(now) - arg[0])]
            if new != now:
                states = states[:position + 1] + [new]
                position += 1
            out.append([None, states[position]])
        else:
            target = position + (1 if op == "redo" else -1)
            ok = 0 <= target < len(states)
            position = target if ok else position
            out.append([ok, states[position]])
    return out


def call(module, args):
    ops, big = args
    editor = module.Editor()
    if not big:
        return [[getattr(editor, op)(*arg), editor.text] for op, *arg in ops]
    editor.type("x" * 1_000_000)
    tracemalloc.start()
    try:
        for i in range(1000):
            editor.type("y") if i % 2 == 0 else editor.delete(1)
        used = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    while editor.undo():
        pass
    editor.redo()
    return ["ok" if used < 100_000_000 else f"1000 small changes needed {used // 1_000_000} MB", len(editor.text)]


def cases():
    t, d, u, r = (lambda s: ["type", s]), (lambda n: ["delete", n]), ["undo"], ["redo"]
    rows = [
        ([t("ab"), t("c"), u, u, r, t("x"), r, u], "statement"),
        ([u, r, t("a"), u, u, r, r], "nothing left"),
        ([t("hello"), d(2), u, r, u, u], "undo a delete"),
        ([t("ab"), d(10), u, d(1), u, u], "delete more than there is"),
        ([t("a"), t("b"), u, t(""), r], "typing nothing keeps redo"),
        ([d(3), u, t("a"), u, d(1), r], "deleting nothing isn't a step"),
        ([t("abc"), d(0), u, u], "delete 0"),
        ([t("one "), t("two "), u, t("three"), u, u, r, r, r], "a new branch"),
    ]
    return [{"ops": o, "big": False, "_name": n} for o, n in rows] + [
        {"ops": [], "big": True, "_name": "1000 changes to a long text"}]


def build():
    return Problem(slug="text_editor", title="Challenge: Undo and redo in an editor", difficulty="medium",
                   summary="challenge, choose the method", params=["ops", "big"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Two lists used as stacks do the work: changes that were made, and changes that were taken back. `undo` moves a note from the first to the second, `redo` moves it back, and a new change empties the second.

Each change is written as "this was removed, that was added". Undoing swaps the two. With this form, `type` and `delete` share all of their code, and so would a later `replace`.

The note for a deletion must contain the deleted **text**. The number alone isn't enough to bring it back. Storing the complete text at each step is simpler, but a thousand small changes to a million characters need about a gigabyte.

The text itself is a list of characters, because changing the end of a list is cheap, while each change to a string copies all of it.

```python
class Editor:
    def __init__(self):
        self._text = []                         # single characters
        self._done = []                         # changes as (removed, added)
        self._undone = []

    @property
    def text(self):
        return "".join(self._text)

    def _replace_end(self, old, new):
        if old:
            del self._text[-len(old):]
        self._text.extend(new)

    def _change(self, removed, added):
        if not removed and not added:
            return
        self._replace_end(removed, added)
        self._done.append((removed, added))
        self._undone.clear()

    def type(self, text):
        self._change("", text)

    def delete(self, n):
        start = max(0, len(self._text) - n)
        self._change("".join(self._text[start:]), "")

    def undo(self):
        if not self._done:
            return False
        removed, added = self._done.pop()
        self._replace_end(added, removed)
        self._undone.append((removed, added))
        return True

    def redo(self):
        if not self._undone:
            return False
        removed, added = self._undone.pop()
        self._replace_end(removed, added)
        self._done.append((removed, added))
        return True
```

## Repair: The basket that knows too much
id: repair_basket
difficulty: medium
minutes: 20
concepts: existing code, classes, shared state

An online shop has a class for shopping baskets. In the tests there was one customer, and all was well. Now there are many, and the support team gets strange mails:

- "There's a product in my basket that I never added."
- "I removed one of my three teas, and all of them were gone."
- "I copied my basket for a friend. Then I changed mine, and the friend's changed too."

This is what `class Basket` should do:

| Call | Effect |
|---|---|
| `Basket(owner)` | an empty basket |
| `add(name, count=1)` | adds that many pieces; a `count` below 1 raises a `ValueError` and changes nothing |
| `remove(name)` | removes **one** piece; if there is none, raises a `KeyError` |
| `count(name)` | the number of pieces, 0 if there are none |
| `copy(owner)` | a new basket for another owner with the same content; later changes to one don't affect the other |
| `names()` | the sorted names of the products in the basket |

Find the causes and repair them. There are more bugs than mails.

### Hints
- For each mail, write three or four lines that show the problem. Then you can check your repair.
- `items` is written directly under `class Basket:`. To whom does it belong, and how many of it are there?
- `=` gives a second name to the same object. Where does that happen here?
- Compare each row of the table with its method, also for unusual values: a count of 0, or a product whose last piece was removed.

### Starter
```python
class Basket:
    items = {}

    def __init__(self, owner):
        self.owner = owner

    def add(self, name, count=1):
        self.items[name] = self.items.get(name, 0) + count
        if count < 1:
            raise ValueError("count must be at least 1")

    def remove(self, name):
        del self.items[name]

    def count(self, name):
        return self.items[name]

    def copy(self, owner):
        other = Basket(owner)
        other.items = self.items
        return other

    def names(self):
        return sorted(self.items)
```

### Solution
```python
class Basket:
    def __init__(self, owner):
        self.owner = owner
        self.items = {}

    def add(self, name, count=1):
        if count < 1:
            raise ValueError("count must be at least 1")
        self.items[name] = self.items.get(name, 0) + count

    def remove(self, name):
        self.items[name] -= 1                   # a KeyError if there is no such product
        if self.items[name] == 0:
            del self.items[name]

    def count(self, name):
        return self.items.get(name, 0)

    def copy(self, owner):
        other = Basket(owner)
        other.items = dict(self.items)
        return other

    def names(self):
        return sorted(self.items)
```

### Files
```python file=problem.py
from gymkit.spec import Problem


class Model:
    def __init__(self, owner, pieces=()):
        self.owner, self.pieces = owner, list(pieces)

    def add(self, name, count=1):
        if count < 1:
            raise ValueError(count)
        self.pieces += [name] * count

    def remove(self, name):
        if name not in self.pieces:
            raise KeyError(name)
        self.pieces.remove(name)

    def count(self, name):
        return self.pieces.count(name)

    def copy(self, owner):
        return Model(owner, self.pieces)

    def names(self):
        return sorted(set(self.pieces))


def drive(cls, ops):
    baskets, out = {}, []
    for who, op, *args in ops:
        try:
            if op == "new":
                baskets[who] = cls(who)
            elif op == "copy":
                baskets[args[0]] = baskets[who].copy(args[0])
                out.append(baskets[args[0]].owner)
            else:
                got = getattr(baskets[who], op)(*args)
                if op in ("count", "names"):
                    out.append(got)
        except (KeyError, ValueError) as e:
            out.append(type(e).__name__)
    return out


def reference(ops):
    return drive(Model, ops)


def call(module, args):
    return drive(module.Basket, args[0])


def cases():
    a, b = ["ann", "new"], ["bob", "new"]
    rows = [
        ([a, ["ann", "add", "tea"], ["ann", "names"], ["ann", "count", "tea"], ["ann", "count", "milk"]], "one basket"),
        ([a, b, ["ann", "add", "tea"], ["bob", "names"], ["bob", "count", "tea"]], "two customers"),
        ([a, ["ann", "add", "tea", 3], ["ann", "remove", "tea"], ["ann", "count", "tea"]], "remove one of three"),
        ([a, ["ann", "add", "tea"], ["ann", "remove", "tea"], ["ann", "names"], ["ann", "remove", "tea"], ["ann", "names"]], "remove the last piece"),
        ([a, ["ann", "add", "tea"], ["ann", "copy", "cy"], ["ann", "add", "milk"], ["cy", "add", "salt"], ["ann", "names"], ["cy", "names"]], "a copy is independent"),
        ([a, ["ann", "add", "tea", 0], ["ann", "names"], ["ann", "add", "tea", -2], ["ann", "count", "tea"]], "bad counts change nothing"),
    ]
    return [{"ops": o, "_name": n} for o, n in rows]


def build():
    return Problem(slug="repair_basket", title="Repair: The basket that knows too much", difficulty="medium",
                   summary="existing code, classes, shared state", params=["ops"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
| Problem | Cause | Repair |
|---|---|---|
| products of other customers | `items = {}` under `class` is **one** dict for all instances | create it in `__init__` |
| all teas gone | `del` removes the entry, not one piece | subtract 1, delete the entry at 0 |
| the friend's copy changes | `other.items = self.items` is a second name for the same dict | `dict(self.items)` makes a new one |
| a refused `add` changes the basket | it changes first and checks afterwards | check first |
| `count` fails for unknown products | `[]` raises a `KeyError` | `get(name, 0)` |

The first and the third are the same mistake in different clothes: two names, one object. Constants such as `LEVELS` in the lesson on sorting may live in the class, because nobody changes them.

```python
class Basket:
    def __init__(self, owner):
        self.owner = owner
        self.items = {}

    def add(self, name, count=1):
        if count < 1:
            raise ValueError("count must be at least 1")
        self.items[name] = self.items.get(name, 0) + count

    def remove(self, name):
        self.items[name] -= 1                   # a KeyError if there is no such product
        if self.items[name] == 0:
            del self.items[name]

    def count(self, name):
        return self.items.get(name, 0)

    def copy(self, owner):
        other = Basket(owner)
        other.items = dict(self.items)
        return other

    def names(self):
        return sorted(self.items)
```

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

Chapter 13 goes further: replacing a file so that nobody ever sees half of it, reading only the end, and files that aren't text.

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

## Challenge: Settings that include other files
id: load_settings
difficulty: hard
minutes: 30
concepts: challenge, choose the method

A program has settings for all machines in one file and special ones in others. So a settings file can **include** another one:

```text
# base.conf                     # server.conf
port = 80                       include base.conf
name = demo                     port = 8080
```

Write `load_settings(path)`, which returns a dict of strings. For `server.conf`, that's `{"port": "8080", "name": "demo"}`.

- Lines are handled from top to bottom. If a key appears again, the later value wins, and that includes values from included files.
- `key = value`: cut at the first `=`. Remove spaces around both parts. The value may be empty, the key may not.
- `include FILE`: handle that file's lines here. `FILE` is relative to the folder of the file that **contains** the line, and it may contain spaces.
- Ignore empty lines and lines whose first character, after spaces, is `#`.
- Any other line raises a `ValueError` whose message contains the file's name and the line number, such as `server.conf:3`.
- A file that includes itself, directly or through others, raises a `ValueError`. Including the same file twice, one after the other, is allowed.
- If a file doesn't exist, the caller gets the `FileNotFoundError`.
- `include = yes` is an ordinary key with a value, not an include.

Files are encoded in UTF-8.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `Path(path).parent` | the folder of a file |
| `folder / "name.conf"` | the path of a file in that folder |
| `path.resolve()` | the full path without detours, so that `sub/../a.conf` and `a.conf` become equal |

### Hints
- Begin with files that have no `include`. Which of the rules above can you already test?
- What do you have to do for an included file? You have just written a function that does it.
- "A includes B includes A" is forbidden, but "A includes B, then B again" isn't. So "have I seen this file before?" is the wrong question. What is the right one?
- Two different texts can name the same file, such as `a.conf` and `sub/../a.conf`. How do you make them equal before you compare?

### Starter
```python
def load_settings(path):
    pass
```

### Solution
```python
from pathlib import Path


def read_into(settings, path, open_files):
    path = path.resolve()
    if path in open_files:
        raise ValueError(f"{path.name} includes itself")
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            word, _, rest = line.partition(" ")
            if word == "include" and rest.strip() and not rest.strip().startswith("="):
                read_into(settings, path.parent / rest.strip(), open_files | {path})
                continue
            key, equals, value = line.partition("=")
            if equals == "" or key.strip() == "":
                raise ValueError(f"{path.name}:{number}: expected key = value, got {line!r}")
            settings[key.strip()] = value.strip()


def load_settings(path):
    settings = {}
    read_into(settings, Path(path), frozenset())
    return settings
```

### Files
```python file=problem.py
import os
import tempfile
from pathlib import Path

from gymkit.spec import Problem


def model(files, name, active):
    name = os.path.normpath(name).replace(os.sep, "/")
    if name in active:
        raise ValueError("cycle")
    if name not in files:
        raise FileNotFoundError(name)
    out = []
    for number, line in enumerate(files[name].split("\n"), 1):
        line = line.strip()
        if not line or line[0] == "#":
            continue
        if line.startswith("include ") and not line[8:].strip().startswith("="):
            out += model(files, os.path.join(os.path.dirname(name), line[8:].strip()), active + [name])
        elif "=" in line and line.split("=")[0].strip():
            key, value = line.split("=", 1)
            out.append((key.strip(), value.strip()))
        else:
            raise ValueError(f"{os.path.basename(name)}:{number}")
    return out


def reference(files, start):
    try:
        return dict(model(files, start, []))
    except ValueError as e:
        return "ValueError" if str(e) == "cycle" else f"ValueError {e}"
    except FileNotFoundError:
        return "FileNotFoundError"


def call(module, args):
    files, start = args
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
        want = reference(files, start)
        try:
            return module.load_settings(str(Path(folder) / start))
        except ValueError as e:
            place = want[len("ValueError "):] if isinstance(want, str) else ""
            return want if isinstance(want, str) and want.startswith("ValueError") and place in str(e) else f"ValueError {e}"
        except FileNotFoundError:
            return "FileNotFoundError"
        except RecursionError:
            return "RecursionError"


def cases():
    base = "port = 80\nname = demo\n"
    rows = [
        ({"a.conf": base}, "one file"),
        ({"a.conf": "include base.conf\nport = 8080\n", "base.conf": base}, "the later value wins"),
        ({"a.conf": "port = 8080\ninclude base.conf\n", "base.conf": base}, "an include can win too"),
        ({"a.conf": "# x = 1\n\n   # y\n url = http://x?a=b \nempty =\nname=café\ncolor = #fff"}, "comments, equals signs, empty value"),
        ({"a.conf": "include sub/b.conf", "sub/b.conf": "include c.conf\nb = 1", "sub/c.conf": "c = 2", "c.conf": "c = wrong"}, "relative to the including file"),
        ({"a.conf": "include b.conf\nx = 1\ninclude b.conf", "b.conf": "x = 0"}, "the same file twice"),
        ({"a.conf": "include b.conf", "b.conf": "include sub/../a.conf", "sub/x.conf": ""}, "a circle"),
        ({"a.conf": "include a.conf"}, "a file includes itself"),
        ({"a.conf": "x = 1\n\nport 80\n"}, "a bad line"),
        ({"a.conf": "include sub/b.conf", "sub/b.conf": "\n= 5"}, "an empty key in an included file"),
        ({"a.conf": "include nope.conf"}, "a missing file"),
        ({"a.conf": "include my base.conf", "my base.conf": "x = 1"}, "a name with a space"),
        ({"a.conf": "include = yes\nincluded = no"}, "include as a key"),
    ]
    return [{"files": f, "start": "a.conf", "_name": n} for f, n in rows]


def build():
    return Problem(slug="load_settings", title="Challenge: Settings that include other files", difficulty="hard",
                   summary="challenge, choose the method", params=["files", "start"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
A function that handles one file calls **itself** for each `include`. That's recursion, from chapter 4. All calls write into the same dict, in the order of the lines, so "the later one wins" needs no extra code.

The circle needs the right question: is this file **being read right now**, further up the chain? `open_files` holds exactly those files. Each call passes on a new set with itself added, `open_files | {path}`. When the call returns, that set is gone, so including a file twice in a row is fine. With one shared "seen" set, it would be refused.

Without the check, Python stops after about 1000 nested calls with a `RecursionError`. That's a crash and not an answer the user can do something with.

```python
from pathlib import Path


def read_into(settings, path, open_files):
    path = path.resolve()
    if path in open_files:
        raise ValueError(f"{path.name} includes itself")
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            word, _, rest = line.partition(" ")
            if word == "include" and rest.strip() and not rest.strip().startswith("="):
                read_into(settings, path.parent / rest.strip(), open_files | {path})
                continue
            key, equals, value = line.partition("=")
            if equals == "" or key.strip() == "":
                raise ValueError(f"{path.name}:{number}: expected key = value, got {line!r}")
            settings[key.strip()] = value.strip()


def load_settings(path):
    settings = {}
    read_into(settings, Path(path), frozenset())
    return settings
```

## Read code that someone else wrote
id: py_review
minutes: 11
summary: Read a change with a plan: the task first, then the inputs that break it, then the names.
concepts: code review, readable code, AI-written code, edge cases

At work, you read more code than you write. Colleagues ask you to look at a change before it goes live, which is called a **review**. More and more of that code comes from an AI assistant. It's neat and has comments, and it can still be wrong. If you put it into your program, its mistakes are yours.

Take this task: "Return the average of the last `n` measurements. If there are fewer, use those that exist. Without any, return `None`." And this answer:

```text
def recent_average(values, n=10):
    """Return the average of the last n values, handling edge cases."""
    recent = values[-n:]
    return sum(recent) / n
```

It looks fine, and for ten or more values it works. If you only skim it, you say yes. A plan helps you to see more:

| Step | Question | Here |
|---|---|---|
| 1. Task | Which sentence of the task belongs to which line? | "Without any, return `None`" has no line |
| 2. Inputs | What happens for none, one, equal, very large, negative? | 3 values are divided by 10 |
| 3. Limits | Is "from", "up to" or "more than" right? | `n = 0` gives `values[-0:]`, and that's **all** of them |
| 4. Side effects | Does it change something that belongs to the caller? | no |
| 5. Errors | What if something fails? Is it hidden? | nothing is caught |
| 6. Reading | Do the names say what they mean? | yes |

Don't trust your reading alone. Turn each suspicion into a call and look at what comes out:

```python
def recent_average(values, n=10):
    recent = values[-n:]
    return sum(recent) / n


def repaired(values, n=10):
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    recent = values[-n:]
    if not recent:
        return None
    return sum(recent) / len(recent)


assert recent_average([4] * 12) == repaired([4] * 12) == 4      # the easy case hides the bug
print(recent_average([4, 4, 4]), repaired([4, 4, 4]), repaired([]))
```

The program prints `1.2 4.0 None`.

The average of 4, 4 and 4 is not 1.2. That one line convinces everybody faster than a long explanation.

**How to say it.** A good comment names the input, what happens and what should happen: "For 3 values it returns 1.2 instead of 4, because it divides by `n`." It's about the code and not about the person. Say what *must* change, and mark what is only your taste.

**What makes code easy to read** is mostly the same everywhere:

| Instead of | Better | Why |
|---|---|---|
| `d`, `tmp2`, `data` | `days_late` | the reader doesn't have to guess |
| one function with 80 lines | several, each with one job | you can test and name each part |
| `if not x: ... else:` around everything | return early for the special cases | the main path isn't nested |
| `86400` in the middle of a line | `SECONDS_PER_DAY` | the number gets a meaning |
| `except Exception: pass` | catch the one error you expect | other errors stay visible |
| `# add 1 to i` | a comment that says **why** | the code already says what |

If an assistant writes code for you, use the same table. Give it the exact task, ask for tests of the edge cases, and then check yourself which cases are missing. Asking "are you sure?" proves nothing.

The next lab is about step 2: you write the tests that show whether a function is right. Later chapters have labs named *Review*, where you get the task and an assistant's code.

## Test: Find the holes in a discount
id: test_discount
difficulty: medium
minutes: 20
concepts: existing code, testing, boundaries

A colleague will rewrite the discount code of a shop next week. Before that, someone has to write tests that notice if anything changes. That's you.

`discount(cents, member, code=None)` returns the price in cents after the discount. These are the rules:

1. Orders of 10 000 cents **or more** get 10 percent off.
2. Members get 5 percent off, whatever the amount.
3. The code `"SPRING"` gives 500 cents off. Every other code raises a `ValueError`. No code is `None`.
4. Percentages are **added**: a member with a large order gets 15 percent off. The code comes off after that.
5. Fractions of a cent are rounded down, in the shop's favor or not. The result is never below 0.

Write `check(discount)` with `assert` statements. It must accept two correct versions, which are written differently, and reject **eight** broken ones.

### Hints
- Go through the rules. For each, write one input for which a small mistake changes the result.
- `or more` has a limit. Test the last amount without and the first with the discount.
- 15 percent together, or 10 percent and then 5 percent of the rest: for which amount do they differ?
- Rounding shows only if there is something to round. Which amounts give a fraction at 5 percent?
- What should happen with an unknown code? And with an order that is smaller than what the code takes off?

### Starter
```python
def check(discount):
    assert discount(2000, False) == 2000
```

### Solution
```python
def check(discount):
    assert discount(2000, False) == 2000
    assert discount(9999, False) == 9999
    assert discount(10000, False) == 9000
    assert discount(2000, True) == 1900
    assert discount(20000, True) == 17000
    assert discount(1001, True) == 950
    assert discount(2000, False, "SPRING") == 1500
    assert discount(20000, True, "SPRING") == 16500
    assert discount(10000, False, "SPRING") == 8500
    assert discount(300, False, "SPRING") == 0
    assert discount(0, True) == 0
    for code in ["WINTER", "spring", ""]:
        try:
            discount(2000, False, code)
        except ValueError:
            continue
        raise AssertionError(f"accepted the code {code!r}")
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def make(limit=10_000, inclusive=True, chained=False, member=5, rounding="down", floor=True, any_code=False,
         code_first=False, falsy=False, needs_amount=False):
    def discount(cents, member_flag, code=None):
        if code is not None and code != "SPRING" and not any_code and not (falsy and not code):
            raise ValueError(code)
        off = 500 if code == "SPRING" else 0
        large = cents >= limit if inclusive else cents > limit
        if code_first:
            cents, off = max(0, cents - off), 0
        big, small = (10 if large else 0), (member if member_flag and (large or not needs_amount) else 0)
        if chained:
            total = cents * (100 - big) // 100 * (100 - small) // 100
        elif rounding == "down":
            total = cents * (100 - big - small) // 100
        else:
            total = -(-cents * (100 - big - small) // 100)
        total -= off
        return max(0, total) if floor else total
    return discount


def other_correct(cents, member, code=None):
    percent = 100
    if code not in (None, "SPRING"):
        raise ValueError("unknown code")
    if cents > 9_999:
        percent -= 10
    if member:
        percent -= 5
    result = (cents * percent - cents * percent % 100) // 100
    if code:
        result = result - 500 if result > 500 else 0
    return result


IMPLS = {
    "correct": make(), "correct, written differently": other_correct,
    "limit not included": make(inclusive=False), "10 percent, then 5 percent": make(chained=True),
    "rounds up": make(rounding="up"), "below zero": make(floor=False), "accepts every code": make(any_code=True),
    "code comes off first": make(code_first=True), "ignores an empty code": make(falsy=True),
    "members only from the limit on": make(needs_amount=True),
}


def reference(names):
    return [n.startswith("correct") for n in names]


def call(module, args):
    out = []
    for n in args[0]:
        try:
            module.check(IMPLS[n])
            out.append(True)
        except Exception:
            out.append(False)
    return out


def cases():
    good = ["correct", "correct, written differently"]
    return [{"names": good, "_name": "accepts correct versions"}] + [
        {"names": good + [n], "_name": f"rejects: {n}"} for n in IMPLS if n not in good]


def build():
    return Problem(slug="test_discount", title="Test: Find the holes in a discount", difficulty="medium",
                   summary="existing code, testing, boundaries", params=["names"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Each broken version is right for most inputs. What catches it is one well-chosen input:

| Broken version | Caught by |
|---|---|
| limit not included | exactly 10 000 |
| 10 percent, then 5 percent | a member with 20 000: 17 000 or 17 100 |
| rounds up | a member with 1001: 950.95 |
| below zero | 300 with the code |
| accepts every code, ignores an empty code | `"WINTER"` and `""` |
| code comes off first | a large order with the code: 8500 or 9500 |
| members only from the limit on | a member with a small order |

Writing down the current behavior before you change old code is common practice. Such tests are called **characterization tests**.

```python
def check(discount):
    assert discount(2000, False) == 2000
    assert discount(9999, False) == 9999
    assert discount(10000, False) == 9000
    assert discount(2000, True) == 1900
    assert discount(20000, True) == 17000
    assert discount(1001, True) == 950
    assert discount(2000, False, "SPRING") == 1500
    assert discount(20000, True, "SPRING") == 16500
    assert discount(10000, False, "SPRING") == 8500
    assert discount(300, False, "SPRING") == 0
    assert discount(0, True) == 0
    for code in ["WINTER", "spring", ""]:
        try:
            discount(2000, False, code)
        except ValueError:
            continue
        raise AssertionError(f"accepted the code {code!r}")
```

# 7 · Types and pattern matching
Core: Type hints, protocols, match, dataclass schemas and descriptors.

## Type hints
id: py_types
minutes: 9
summary: Write down what goes in and what comes out, and let a checker find mismatches before the program runs.
concepts: type hints, Optional, unions, mypy

> [!NOTE]
> After this chapter you can:
> - say with type hints what a function takes and returns
> - take nested data apart by its shape (lab *Decode webhook events*)
> - turn a settings file into checked objects (lab *Load a config into dataclasses*)
> - answer a nested query (lab *Challenge: Answer a search query*)

A colleague left you this function:

```text
def total(prices, discount):
```

Is `discount` the number `0.1`, the number `10`, or the text `"10%"`? You'd have to read the body, or find a place that calls it. Guess wrong, and the program fails while it runs, perhaps at a customer's.

You could write the answer in a comment, but nobody notices when a comment is wrong. **Type hints** put it in the first line of the function, in a form that programs can check:

```pycon
>>> def total(prices: list[int], discount: float = 0.0) -> int:
...     return round(sum(prices) * (1 - discount))
>>> total([100, 50], 0.1)
135
```

Read it aloud: "`prices` is a list of ints, `discount` is a float and 0.0 if you leave it out, and the result is an int". The type follows a colon, and the arrow `->` gives the type of the result.

These forms cover most of what you'll write:

| Hint | Means | Example value |
|---|---|---|
| `int`, `float`, `str`, `bool` | one simple value | `3`, `0.5`, `"ann"`, `True` |
| `list[int]` | a list, every item an int | `[1, 2]` |
| `dict[str, int]` | a dict from strings to ints | `{"tea": 3}` |
| `set[str]` | a set of strings | `{"a", "b"}` |
| `tuple[str, int]` | exactly two items: a string, then an int | `("tea", 3)` |
| `tuple[int, ...]` | a tuple of any length, all ints | `(1, 2, 3)` |
| `int \| str` | either an int or a string | `7` or `"7"` |
| `str \| None` | a string, or nothing | `"ann"` or `None` |
| `User` | an object of your class `User` | `User("ann")` |
| `-> None` | the function returns nothing useful | |
| `Any` | anything; checking is switched off | |

Variables can have hints too. You need them mostly for empty containers, where the value doesn't show what will go in: `names: list[str] = []`.

**Python doesn't check hints.** It stores them and runs the code whatever you pass. The checking is done by a separate program, such as mypy, or by your editor. It reads the code without running it and compares every call with the signature:

```sh
python -m pip install mypy
mypy shop.py     # Argument 2 to "total" has incompatible type "str"; expected "float"
```

So the benefit comes before the first run: a wrong argument is underlined while you type.

The most valuable hint is `| None`. A function that may find nothing says so, and the checker complains about every caller that forgets that case:

```python
def find_price(prices: dict[str, int], name: str) -> int | None:
    return prices.get(name)


def label(prices: dict[str, int], name: str) -> str:
    price = find_price(prices, name)
    # price + 1 here: the checker complains, price may be None
    if price is None:
        return f"{name}: not sold"
    return f"{name}: {price + 1}"               # from here on, it knows price is an int


menu: dict[str, int] = {"tea": 3}
assert label(menu, "tea") == "tea: 4"
assert label(menu, "cake") == "cake: not sold"


def double(n: int) -> int:
    return n * 2


print(double("ab"))                             # wrong type, and Python runs it anyway
```

The program prints `abab`.

The last line shows both sides. Python followed the code and repeated the string. mypy would have reported the call before you ever ran it.

You don't have to put hints everywhere. Start with the functions that other files call. Inside a function, the checker works out most types by itself: after `n = 5`, it knows that `n` is an int.

You meet `Any` with data from outside, such as parsed JSON. Convert that data into typed objects at the edge of your program, and the rest can rely on the types.

## Hints that accept more
id: py_type_shapes
minutes: 9
summary: Describe what a function needs from its arguments, so that it works with every type that can do it.
concepts: Iterable, Callable, TypeVar, Protocol

This function adds up lengths, and its hint says "list":

```text
def total_length(names: list[str]) -> int:
    return sum(len(name) for name in names)
```

Pass it a set, a tuple or an open file, and it works. But the checker complains, because none of these is a list. The hint promised more than the function needs. All it does is loop, so it should ask for **something you can loop over**: `Iterable[str]`.

The names for such abilities are in `collections.abc`:

| Your function only | Ask for | Fits |
|---|---|---|
| loops over it once | `Iterable[str]` | list, tuple, set, dict keys, file, generator |
| also needs `len` and positions | `Sequence[str]` | list, tuple |
| looks up keys, changes nothing | `Mapping[str, int]` | dict, `Counter`, `defaultdict` |
| calls it | `Callable[[str], bool]` | a function that takes a string and returns a bool |

The rule of thumb: for parameters, ask for as little as you need. For results, be exact.

**The same type in and out.** `first_or(items, default)` returns the first item, or the default. With a list of ints it gives an int, with strings a string. `Any` would allow that, but then the checker knows nothing about the result. You want to say "whatever type goes in, comes out". A **`TypeVar`** is a name for that unknown type:

```text
T = TypeVar("T")

def first_or(items: Iterable[T], default: T) -> T:

first_or([5, 8], 0)       T is int, so the result is an int
first_or(["a"], "")       T is str, so the result is a string
```

Since Python 3.12 you can write `def first_or[T](items: Iterable[T], default: T) -> T:` and leave out the `TypeVar` line.

**Your own ability.** A report should go to a file today and into memory in a test. The function needs only one thing from its target: a `write` method. A **`Protocol`** is a class that lists the methods you need. Every object that has them fits, and its class doesn't have to mention the protocol:

```python
from collections.abc import Callable, Iterable
from typing import Protocol, TypeVar

T = TypeVar("T")


def first_or(items: Iterable[T], default: T) -> T:
    for item in items:
        return item
    return default


def count_if(items: Iterable[T], test: Callable[[T], bool]) -> int:
    return sum(1 for item in items if test(item))


class Target(Protocol):                         # anything that has this method
    def write(self, text: str) -> int: ...


class Memory:                                   # fits Target without naming it
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> int:
        self.lines.append(text)
        return len(text)


def report(names: Iterable[str], out: Target) -> int:
    return sum(out.write(name) for name in names)


assert first_or([5, 8], 0) == 5 and first_or([], "none") == "none"
assert count_if({1, 5, 8}, lambda n: n > 4) == 2        # a set is fine too

memory = Memory()
written = report(("ann", "bob"), memory)                # an open file would fit as well
print(written, memory.lines)
```

The program prints `6 ['ann', 'bob']`.

The `...` in the protocol is real code. It stands for "no body here", because a protocol only describes the method.

You've relied on this idea since chapter 5: Python never asks what an object *is*, only whether it has the method you call. A protocol writes that down, so that the checker can tell you before the run when something is missing.

Don't reach for these forms first. `list[str]` is a good hint until somebody wants to pass something else.

## Match on the shape of data
id: py_match
minutes: 9
summary: Describe what the data should look like and get its parts in the same step.
concepts: match, patterns, guards, validation

Data from outside is nested, and you can't trust its form. Suppose a drawing program sends you this message, and you want the first point of the path:

```text
{"kind": "path", "points": [[0, 1], [2, 3]]}
```

With `if`, you have to check every level before you may touch the next one:

```text
if isinstance(message, dict) and message.get("kind") == "path":
    points = message.get("points")
    if isinstance(points, list) and points:
        first = points[0]
        if isinstance(first, list) and len(first) == 2:
            x, y = first
```

Five checks for two numbers, and the shape of the data is hard to see in them.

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

When something happens in one web service, it can send a message to another one. Such a message is called a **webhook**. A bot receives them as nested dicts and lists, and turns each into a command. `solve(events)` returns one list per event:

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
- Write one pattern for each row of the table. Which rows overlap, so that their order matters?
- For the last commit, you need a list pattern with a star. The star may stand at the beginning, too.
- `by` can be missing, `None`, or a dict without a proper name. Three patterns, or a second, smaller `match` for that one value?
- What does `case int(level)` do with `True`? Which case has to come before it?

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

Your program reads its settings from a file, and they should become an object. For one class, you'd write it by hand:

```text
def load_server(data):
    if not isinstance(data["host"], str):
        raise ValueError("host must be a string")
    if not isinstance(data["port"], int):
        raise ValueError("port must be a number")
    return Server(data["host"], data["port"])
```

Then comes `load_database`, `load_mail`, and each new field has to be added in two places. But the class already says it all: `host: str`, `port: int`. So let the program **read the definition** and write the loader once.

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

These are the questions you need:

| Question | Ask | For `list[str]` | For `int` |
|---|---|---|---|
| Which fields does a dataclass have? | `dataclasses.fields(cls)` | | |
| Which type does each field expect? | `get_type_hints(cls)` | | |
| Is this type a dataclass? | `dataclasses.is_dataclass(tp)` | `False` | `False` |
| What's the outer type? | `get_origin(tp)` | `list` | `None` |
| What's inside the brackets? | `get_args(tp)` | `(str,)` | `()` |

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

`describe` calls **itself** for the parts, like the functions for nested folders in chapter 4: the element type of a list, the type inside an optional, each field of a dataclass. The parts are types too, only smaller, until a plain class such as `str` is reached.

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
- Which forms can a field type have? The lesson's `describe` handles each of them. Your function follows the same cases, but it has a value next to the type.
- You should report every problem, not only the first. So what should happen at a wrong value instead of `raise`? Where do the messages go?
- Each message needs its path. Which argument grows when you go into a field, and how does it grow in a list?
- You can't build a dataclass if one of its required fields is missing. How do you find out whether this part had problems of its own?
- `isinstance(True, int)` is `True`. Which question gives a different answer for `True` and `1`?

### Starter
```python
import dataclasses
from typing import get_args, get_origin, get_type_hints


class ConfigError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))     # let Exception store the message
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

> [!TIP]
> This lesson and its lab look behind the scenes of Python. The rest of the Core part doesn't need them, so you can skip both the first time and come back later.

An account's balance and its limit must never be negative. With `@property` from chapter 5, each attribute needs its own pair of methods: one that runs on reading, and a second, marked `.setter`, that runs on `a.balance = ...`:

```text
@property
def balance(self):
    return self._balance

@balance.setter
def balance(self, value):
    if value < 0:
        raise ValueError("balance must not be negative")
    self._balance = value

# ... and the same eight lines again for limit
```

With ten such attributes you'd have eighty lines that differ only in a name. You want to write the rule once and say "this attribute follows it". For that, you have to know what Python does at `a.balance`.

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

You can step in here. Before it touches the instance's dict, Python looks at the **class**. If the class has an attribute with that name, and that object has a `__set__` method, then `a.balance = 6` doesn't store anything. It calls the method. Reading calls `__get__` in the same way. Such an object is a **descriptor**:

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

The three methods have fixed jobs:

| Method | Called when | Its job |
|---|---|---|
| `__set_name__(self, owner, name)` | the class is created, once per attribute | remember the attribute's name |
| `__get__(self, obj, owner)` | `a.balance` is read | return the value of this `obj` |
| `__set__(self, obj, value)` | `a.balance = value` | check the value, then store it for this `obj` |

Keep track of who `self` is. There is **one** `Logged` object for `balance`, shared by all accounts. If it stored the value on itself (`self.value = value`), all accounts would have the same balance. So the value goes into `obj.__dict__`, and `obj` is the account.

Thanks to `__set_name__` you don't have to repeat the name, as in `balance = Logged("balance")`.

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
- Who is `self` in `__set__`, and who is `obj`? Which of them is there once per attribute, and which once per object?
- Take `Logged` from the lesson. Which two checks do you need before it stores the value, and in which order?
- Try to read an attribute that was never set. Which exception do you get, and which one does the task ask for?
- For messages with the attribute's name, the descriptor has to know it. Which method tells it?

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

## Challenge: Answer a search query
id: search_query
difficulty: medium
minutes: 25
concepts: challenge, choose the method

A web shop lets other programs search its products. They send a query as nested data, and you decide for each product whether it fits:

```text
{"and": [{"field": "price", "op": "<", "value": 500},
         {"not": {"field": "color", "op": "=", "value": "red"}}]}
```

Write `solve(products, query)`, which returns the products that fit, in their original order. A product is a dict. A query has one of these forms:

| Form | Fits if |
|---|---|
| `{"field": f, "op": "=", "value": v}` | the product has the field `f`, and it equals `v` |
| `{"field": f, "op": "<", "value": v}` | it has the field, and it's smaller than `v`; the same for `">"` |
| `{"and": [q1, q2, ...]}` | all of them fit; an empty list always fits |
| `{"or": [q1, q2, ...]}` | at least one fits; an empty list never fits |
| `{"not": q}` | `q` doesn't fit |

- `<` and `>` compare only two numbers or two strings. For any other combination, such as `"12" < 5`, the product doesn't fit.
- Return `None` if the query has any other form, at **any depth**, even if there are no products. That includes unknown operators, additional keys and an `and` without a list.
- A field name must be a string. No number in the data is `True` or `False`.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `case {"a": x, **rest}` | a dict pattern accepts additional keys; `rest` is a dict with them |
| `case ... if condition` | the case fits only if the condition is true too |

### Hints
- What is the simplest query? Write a function for that one first.
- A `not` contains a query, and an `and` contains several. Who can answer those for you?
- A query can be wrong in a branch that no product ever reaches. When do you have to find that out?
- One function can check the form, and another one can answer. Or one function turns the query into something you can call for each product.

### Starter
```python
def solve(products, query):
    pass
```

### Solution
```python
def comparable(a, b):
    numbers = isinstance(a, (int, float)) and isinstance(b, (int, float))
    return numbers or (isinstance(a, str) and isinstance(b, str))


OPERATORS = {
    "=": lambda a, b: a == b,
    "<": lambda a, b: comparable(a, b) and a < b,
    ">": lambda a, b: comparable(a, b) and a > b,
}


def build(query):
    """Turn a query into a function product -> bool. Raises ValueError for a bad query."""
    match query:
        case {"field": str(field), "op": str(op), "value": value, **rest} if op in OPERATORS and not rest:
            compare = OPERATORS[op]
            return lambda product: field in product and compare(product[field], value)
        case {"and": [*parts], **rest} if not rest:
            checks = [build(part) for part in parts]
            return lambda product: all(check(product) for check in checks)
        case {"or": [*parts], **rest} if not rest:
            checks = [build(part) for part in parts]
            return lambda product: any(check(product) for check in checks)
        case {"not": part, **rest} if not rest:
            check = build(part)
            return lambda product: not check(product)
    raise ValueError(f"bad query: {query!r}")


def solve(products, query):
    try:
        fits = build(query)
    except ValueError:
        return None
    return [product for product in products if fits(product)]
```

### Tests
```python
solve([{"price": 400}, {"price": 500}, {"price": 600}], {"field": "price", "op": "<", "value": 500}) == [{"price": 400}]
solve([{"price": 400}, {"price": 500}, {"price": 600}], {"field": "price", "op": ">", "value": 500}) == [{"price": 600}]
solve([{"price": 400, "color": "red"}, {"price": 400, "color": "blue"}, {"price": 400}], {"and": [{"field": "price", "op": "<", "value": 500}, {"not": {"field": "color", "op": "=", "value": "red"}}]}) == [{"price": 400, "color": "blue"}, {"price": 400}]
solve([{"a": 1}, {"a": 2}, {"b": 1}], {"or": [{"field": "a", "op": "=", "value": 2}, {"field": "b", "op": "=", "value": 1}]}) == [{"a": 2}, {"b": 1}]
solve([{"a": 1}], {"and": []}) == [{"a": 1}]
solve([{"a": 1}], {"or": []}) == []
solve([{"a": "12"}, {"a": 3}, {"a": None}, {"a": "b"}], {"field": "a", "op": "<", "value": 5}) == [{"a": 3}]
solve([{"a": "12"}, {"a": 3}, {"a": "b"}], {"field": "a", "op": ">", "value": "2"}) == [{"a": "b"}]
solve([{"a": None}, {"b": 1}], {"field": "a", "op": "=", "value": None}) == [{"a": None}]
solve([{"a": 1.5}, {"a": 1}], {"field": "a", "op": ">", "value": 1}) == [{"a": 1.5}]
solve([{"a": 1}], {"not": {"not": {"field": "a", "op": "=", "value": 1}}}) == [{"a": 1}]
solve([{"a": 1}], {"field": "a", "op": "~", "value": 1}) == None
solve([], {"field": "a", "op": "~", "value": 1}) == None
solve([{"a": 1}], {"or": [{"field": "a", "op": "=", "value": 1}, {"oops": 1}]}) == None
solve([{"a": 1}], {"and": [{"field": "a", "op": "=", "value": 9}, {"not": []}]}) == None
solve([{"a": 1}], {"and": {"field": "a", "op": "=", "value": 1}}) == None
solve([{"a": 1}], {"field": "a", "op": "="}) == None
solve([{"a": 1}], {"field": "a", "op": "=", "value": 1, "limit": 3}) == None
solve([{"a": 1}], {"and": [], "or": []}) == None
solve([{"a": 1}], {"field": 7, "op": "=", "value": 1}) == None
solve([{"a": 1}], {}) == None
solve([{"a": 1}], "a = 1") == None
solve([{"a": 1}], {"field": "a", "op": ["="], "value": 1}) == None
```

### Editorial
A query contains queries, so the function that handles one calls itself for the parts. This is recursion on the **shape of the data**: one case per form, and the simplest form ends it.

`build` works in two phases, like the dispatch lesson in chapter 4. It turns the whole query into a function first, and any mistake shows up there. If you check the form only while you answer, `any` stops at the first part that fits and never sees the bad one after it. With no products, you'd notice nothing at all.

A dict pattern in `match` accepts additional keys. `**rest` collects them, and the condition behind `if` refuses them.

```python
def comparable(a, b):
    numbers = isinstance(a, (int, float)) and isinstance(b, (int, float))
    return numbers or (isinstance(a, str) and isinstance(b, str))


OPERATORS = {
    "=": lambda a, b: a == b,
    "<": lambda a, b: comparable(a, b) and a < b,
    ">": lambda a, b: comparable(a, b) and a > b,
}


def build(query):
    """Turn a query into a function product -> bool. Raises ValueError for a bad query."""
    match query:
        case {"field": str(field), "op": str(op), "value": value, **rest} if op in OPERATORS and not rest:
            compare = OPERATORS[op]
            return lambda product: field in product and compare(product[field], value)
        case {"and": [*parts], **rest} if not rest:
            checks = [build(part) for part in parts]
            return lambda product: all(check(product) for check in checks)
        case {"or": [*parts], **rest} if not rest:
            checks = [build(part) for part in parts]
            return lambda product: any(check(product) for check in checks)
        case {"not": part, **rest} if not rest:
            check = build(part)
            return lambda product: not check(product)
    raise ValueError(f"bad query: {query!r}")


def solve(products, query):
    try:
        fits = build(query)
    except ValueError:
        return None
    return [product for product in products if fits(product)]
```

# 8 · Iterators and generators
Core: Produce values on demand, read only what you need and merge streams with a heap.

## Generators: values on demand
id: py_generators
minutes: 10
summary: What a for loop does behind the scenes, and how yield produces one value at a time.
concepts: iterators, next, yield, generators, laziness

> [!NOTE]
> After this chapter you can:
> - write functions that produce values one at a time (lab *Batch log lines for upload*)
> - stop reading as soon as you know enough (lab *Read only the errors you need*)
> - work with files that are larger than memory (labs *Merge sorted log streams* and *Challenge: Compare two huge exports*)
> - review code from an AI assistant against its task (lab *Review: Pages from an assistant*)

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

| Word | What it is | Examples |
|---|---|---|
| **iterable** | you can loop over it, as often as you like for a container | list, dict, string, `range` |
| **iterator** | remembers its place, gives the next item, is used up at the end | what `iter(...)` returns, an open file |
| **generator** | an iterator that you write as a function with `yield` | below |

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

If a generator should hand out everything from another iterable, `yield from block` is short for `for line in block: yield line`.

## Batch log lines for upload
id: batch_scans
difficulty: medium
minutes: 14
concepts: generators, yield, lists

Write a generator that partitions lines into consecutive batches of at most `width`. Every batch except possibly the last must be full. Never yield an empty batch. Return `list(...)` of the generator for the grader. `width` is positive.

`["X", "Y", "Z"]` with width 2 gives `[["X", "Y"], ["Z"]]`.

### Hints
- Compare this with the paragraphs in the lesson. What says there that a group is complete, and what says it here?
- What is left when the lines run out? When must you not yield it?
- If all your batches end up empty or equal, look at how you begin a new one. Who still holds the old list?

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
- Which steps does a line go through: find, clean, count? Which of them could read further than necessary?
- Sort the functions you want to use into the two columns of the lesson's table. Is one from the right column among them?
- When do you know that you're done: after the `k`-th match, or when the next line arrives?
- How many lines may you read for `k = 0`?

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

| Call | What it does | Cost |
|---|---|---|
| `heapq.heapify(xs)` | turns a list into a heap, in place | O(n) |
| `heapq.heappush(h, x)` | adds `x` | O(log n) |
| `heapq.heappop(h)` | removes and returns the smallest | O(log n) |
| `h[0]` | looks at the smallest without removing it | O(1) |
| `heapq.heapreplace(h, x)` | removes the smallest, then adds `x` | O(log n) |
| `heapq.nsmallest(k, xs)` | the `k` smallest of any iterable, sorted | O(n log k) |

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
- In the lesson, a heap entry remembered a position in its list. An iterator has no positions. What can you keep instead, to get the replacement later?
- How do you notice that a stream has ended, without an exception?
- Two entries can have the same time. What must come second in your tuple, so that ties are decided as the task says, and the messages are never compared?
- Count your reads for `limit = 1`. After the last entry you hand out, do you still need a replacement?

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

## Challenge: Compare two huge exports
id: diff_exports
difficulty: hard
minutes: 25
concepts: challenge, choose the method

Every night, a system exports all its customers into a file, sorted by customer number. You want to know what changed since yesterday. Each file has many millions of rows, more than fits into memory.

Write `changes(old, new)`. Both arguments are **iterators** of `(number, data)`. The numbers grow from row to row, and no number appears twice in the same export. Produce one tuple per difference, in the order of the numbers:

| Situation | Tuple |
|---|---|
| the number is only in `new` | `("added", number)` |
| the number is only in `old` | `("removed", number)` |
| it's in both, but the data differ | `("changed", number)` |

Rows that are the same in both produce nothing.

Produce each result as soon as you can know it. Never hold more than one unused row of each export. The tests count how many rows you have taken. `data` can be anything, also `None`.

### Hints
- Put your left finger on the first row of one list and your right finger on the first row of the other. What do the two numbers tell you? Which finger moves?
- What do you do when one of the lists has ended?
- `next(rows, something)` returns `something` at the end. Which value can't be mistaken for a row?
- Don't take a new row before you have handed out the result you already know.

### Starter
```python
def changes(old, new):
    pass
```

### Solution
```python
def changes(old, new):
    a = next(old, None)
    b = next(new, None)
    while a is not None or b is not None:
        if b is None or (a is not None and a[0] < b[0]):
            yield ("removed", a[0])
            a = next(old, None)
        elif a is None or b[0] < a[0]:
            yield ("added", b[0])
            b = next(new, None)
        else:
            if a[1] != b[1]:
                yield ("changed", a[0])
            a = next(old, None)
            b = next(new, None)
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def expected(old, new):
    a, b = dict(map(tuple, old)), dict(map(tuple, new))
    out = []
    for n in sorted(a.keys() | b.keys()):
        if n not in a:
            out.append(["added", n])
        elif n not in b:
            out.append(["removed", n])
        elif a[n] != b[n]:
            out.append(["changed", n])
    return out


def reference(old, new, take):
    want = expected(old, new)
    return [want if take is None else want[:take], "ok"]


def call(module, args):
    old, new, take = args
    taken = [0, 0]

    def rows(which, data):
        for row in data:
            taken[which] += 1
            yield tuple(row)

    results = module.changes(rows(0, old), rows(1, new))
    if isinstance(results, (list, tuple, set, dict)) or results is None:
        return [[], "changes must produce its results one by one"]
    out = []
    for result in results:
        out.append(list(result))
        # Everything up to this number was needed, and one more row of each at most.
        for which, data in enumerate((old, new)):
            needed = sum(1 for number, _ in data if number <= result[1])
            if taken[which] > needed + 1:
                return [out, f"took {taken[which]} rows of {'new' if which else 'old'} for the change at {result[1]}"]
        if take is not None and len(out) == take:
            break
    return [out, "ok"]


def cases():
    rows = [
        ([[1, "a"], [2, "b"], [4, "d"]], [[1, "a"], [2, "x"], [3, "c"]], None, "all three kinds"),
        ([], [[1, "a"], [2, "b"]], None, "everything is new"),
        ([[1, "a"], [2, "b"]], [], None, "everything is gone"),
        ([], [], None, "both empty"),
        ([[1, "a"], [5, "e"]], [[1, "a"], [5, "e"]], None, "no change"),
        ([[0, None], [1, 0]], [[0, 0], [1, None]], None, "None and 0 are data"),
        ([[5, "x"]], [[1, "a"], [2, "b"], [5, "x"], [9, "z"]], None, "before and after"),
        ([[i, "same"] for i in range(0, 2000, 2)], [[i, "same"] for i in range(0, 2000, 3)], None, "long exports"),
        ([[i, "old"] for i in range(100_000)], [[i, "new"] for i in range(100_000)], 3, "only the first three"),
    ]
    return [{"old": o, "new": n, "take": t, "_name": name} for o, n, t, name in rows]


def build():
    return Problem(slug="diff_exports", title="Challenge: Compare two huge exports", difficulty="hard",
                   summary="challenge, choose the method", params=["old", "new", "take"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Because both exports are sorted, you never have to look back. Compare the two current numbers. The smaller one can't appear in the other export any more, so it was added or removed. If they are equal, compare the data. This is the merge from the lab before, with another question.

With two dicts, the solution is three lines long, and it needs all rows in memory. That's a good solution for small exports.

Two details decide about the rest. The end of an export is marked by `None` in place of a **row**, so data that are `None` or `0` cause no confusion. And the `yield` comes before the next row is taken. A caller who stops after the first change has then read almost nothing.

```python
def changes(old, new):
    a = next(old, None)
    b = next(new, None)
    while a is not None or b is not None:
        if b is None or (a is not None and a[0] < b[0]):
            yield ("removed", a[0])
            a = next(old, None)
        elif a is None or b[0] < a[0]:
            yield ("added", b[0])
            b = next(new, None)
        else:
            if a[1] != b[1]:
                yield ("changed", a[0])
            a = next(old, None)
            b = next(new, None)
```

## Review: Pages from an assistant
id: review_pages
difficulty: medium
minutes: 20
concepts: existing code, code review, AI-written code

Today, a lot of code is written by AI assistants. It often looks clean, has comments and works for the example. You are still responsible for it once it's in your program. So you have to read it like code from a stranger: compare it with the task, line by line.

This was the task given to an assistant:

> Write `all_items(fetch_page)`, a generator that yields every item of a paged web service. `fetch_page(token)` returns a dict with a list `items` and the token of the next page, `next`. The first page has the token `None`. On the last page, `next` is `None`. A page can be **empty** without being the last one. Fetch a page only when it's needed. If `fetch_page` raises a `TimeoutError`, try the **same** page again, up to 3 attempts per page in total. Then let the error go on. Tokens can be numbers, and 0 is a valid token.

The assistant answered: "Here is a robust, memory-efficient implementation with retry logic!" You find its answer in the editor. It passes the example. Find what's wrong with it and repair it.

### Hints
- Go through the task sentence by sentence, and point at the line that does it. Which sentences have no line, or a line that does something else?
- "Up to 3 attempts **per page**": when is the counter set back?
- Which values count as false in Python? Which of them are allowed here, and mean something?
- `except Exception` catches more than the task asks for. What happens to the other errors?

### Starter
```python
def all_items(fetch_page):
    """Robustly yield all items from a paginated API.

    Handles pagination, retries and memory efficiently.
    """
    token = None
    attempts = 0
    pages = []
    # Loop until all pages have been processed
    while True:
        try:
            page = fetch_page(token)
        except Exception:
            # Retry transient errors
            attempts += 1
            if attempts > 3:
                return
            continue
        # Stop when there is no more data
        if not page["items"]:
            break
        pages.append(page["items"])
        # Move on to the next page
        token = page["next"]
        if not token:
            break
    # Yield the items lazily
    for items in pages:
        yield from items
```

### Solution
```python
def fetch_with_retry(fetch_page, token, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return fetch_page(token)
        except TimeoutError:
            if attempt == attempts:
                raise


def all_items(fetch_page):
    """Yield every item of a paged service. Each page gets up to 3 attempts."""
    token = None
    while True:
        page = fetch_with_retry(fetch_page, token)
        yield from page["items"]
        token = page["next"]
        if token is None:
            return
```

### Files
```python file=problem.py
from gymkit.spec import Problem

ERRORS = {"timeout": TimeoutError, "value": ValueError}


def reference(pages, failures, take):
    """pages: [[token, items, next], ...] in order. failures: {position of the page: [errors before it works]}."""
    out, calls = [], []
    for i, (token, items, _) in enumerate(pages):
        errors = failures.get(str(i), [])
        for n, error in enumerate(errors, 1):
            calls.append(token)
            if error != "timeout" or n == 3:
                return [out, ERRORS[error].__name__, calls]
        calls.append(token)
        for item in items:
            out.append(item)
            if take is not None and len(out) == take:
                return [out, "stopped", calls]
    return [out, "done", calls]


def call(module, args):
    pages, failures, take = args
    by_token = {token: (i, items, following) for i, (token, items, following) in enumerate(pages)}
    left = {int(i): list(errors) for i, errors in failures.items()}
    calls = []

    def fetch_page(token):
        if len(calls) > 50:
            raise RuntimeError("more than 50 calls")
        calls.append(token)
        i, items, following = by_token[token]
        if left.get(i):
            raise ERRORS[left[i].pop(0)]("try again")
        return {"items": list(items), "next": following}

    out = []
    try:
        for item in module.all_items(fetch_page):
            out.append(item)
            if take is not None and len(out) == take:
                return [out, "stopped", calls]
    except Exception as e:
        return [out, type(e).__name__, calls]
    return [out, "done", calls]


def cases():
    three = [[None, ["a", "b"], "p2"], ["p2", ["c"], "p3"], ["p3", ["d"], None]]
    rows = [
        (three, {}, None, "three pages"),
        ([[None, ["a"], "p2"], ["p2", [], "p3"], ["p3", ["b"], None]], {}, None, "an empty page in the middle"),
        ([[None, [], None]], {}, None, "nothing at all"),
        ([[None, ["a"], 0], [0, ["b"], 1], [1, ["c"], None]], {}, None, "0 is a token"),
        (three, {}, 1, "stop after one item"),
        (three, {"0": ["timeout", "timeout"], "1": ["timeout", "timeout"], "2": ["timeout"]}, None, "attempts count per page"),
        (three, {"1": ["timeout"] * 3}, None, "the third attempt fails too"),
        (three, {"1": ["value"]}, None, "another error isn't repeated"),
    ]
    return [{"pages": p, "failures": f, "take": t, "_name": n} for p, f, t, n in rows]


def build():
    return Problem(slug="review_pages", title="Review: Pages from an assistant", difficulty="medium",
                   summary="existing code, code review, AI-written code", params=["pages", "failures", "take"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
| The task says | The code does |
|---|---|
| fetch a page only when it's needed | collects **all** pages first, although a comment says "lazily" |
| a page can be empty | stops at the first empty page |
| 0 is a valid token | `if not token` treats 0 as the end |
| 3 attempts per page | one counter for all pages, and it allows 4 attempts |
| only a `TimeoutError` is repeated | repeats every error, also a typo in your own code |
| let the error go on | `return` ends quietly, and the caller believes the list is complete |

The last one is the most dangerous. Half of the data is missing, and nobody is told.

Notice how the comments describe what the code *should* do. Comments and confident words are not evidence. What helps is the task, sentence by sentence, and a test for each sentence. That's true for code from people as well.

```python
def fetch_with_retry(fetch_page, token, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return fetch_page(token)
        except TimeoutError:
            if attempt == attempts:
                raise


def all_items(fetch_page):
    """Yield every item of a paged service. Each page gets up to 3 attempts."""
    token = None
    while True:
        page = fetch_with_retry(fetch_page, token)
        yield from page["items"]
        token = page["next"]
        if token is None:
            return
```

# 9 · The standard library toolbox
Core: `collections`, `bisect`, `itertools` and `decimal` replace most hand-written helpers.

## A tour of the toolbox
id: py_stdlib
minutes: 8
summary: The modules that replace most helpers you would write yourself, and how to find the right one.
concepts: standard library, collections, itertools, statistics, help

> [!NOTE]
> After this chapter you can:
> - find the module that already does what you need
> - count, group and look up values in sorted lists (labs *Count the top words* and *Fill histogram buckets*)
> - calculate with money and dates without surprises (labs *Split a bill to the cent*, *Challenge: Who has to be reminded?* and *Review: The monthly payment*)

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

| You write | You get |
|---|---|
| `Counter(items)` | how often each item occurs |
| `c[key]` | the count, or 0 |
| `c.update(more)` | the same counter, counted further |
| `c + d` | the sum of both |
| `c - d` | the difference, without counts of 0 or less |
| `c.most_common(3)` | the three largest, as `(item, count)` pairs |
| `c.total()` | the sum of all counts |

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

**Getting the words out of a text.** `"Stop, don't!".split()` gives `"Stop,"` and `"don't!"`, with the punctuation still attached. The module `re` finds the parts that fit a **pattern**, called a regular expression. You write a pattern as `r"..."`, so that Python leaves its special characters alone:

| Pattern | Fits |
|---|---|
| `[a-z]` | one small letter from a to z |
| `[a-z']` | one small letter or an apostrophe |
| `[a-z']+` | one or more of these in a row, as many as possible |

`re.findall(r"[a-z']+", "stop, don't!")` returns the list `["stop", "don't"]`. Patterns can do much more, but this one is enough for the next lab.

## Count the top words
id: top_words
difficulty: easy
minutes: 10
concepts: Counter, re, sorting

Return the `k` most frequent words in `text` as `[word, count]` pairs. Words are runs of lowercase letters and apostrophes after lowercasing the text (`re.findall(r"[a-z']+", text.lower())`). Break ties alphabetically.

`solve("the cat and the hat", 2)` gives `[["the", 2], ["and", 1]]`.

### Hints
- Two steps: count, then rank. Which one does `Counter` do for you completely?
- Look at the end of the lesson. In which order does `most_common` list words with equal counts?
- One direction is down and the other one is up. How did you write such a key in chapter 3?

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

Prometheus is a program that collects measurements from servers, such as how long requests took. It doesn't keep each sample. It counts how many fall below certain bounds, in a **histogram**. The counts are **cumulative**: bucket `le=b` counts samples less than or equal to `b`, and a final `+Inf` bucket counts all samples. `bounds` is sorted and strictly increasing. Return the cumulative counts, one per bound, then the total.

`solve([0.1, 0.5, 1.0], [0.05, 0.1, 0.3, 2.0])` gives `[2, 3, 3, 4]`. A sample equal to a bound belongs in that bucket.

Inputs can have 200 000 samples and 100 bounds: find each sample's bucket with `bisect` rather than scanning the bounds.

### Hints
- First count each sample in exactly one bucket. The cumulative numbers come afterwards.
- A sample of 0.5 belongs to the bucket with the bound 0.5. Try both `bisect` functions on `[0.1, 0.5, 1.0]` with 0.5. Which one gives the right position?
- How many counters do you need for three bounds, if a sample can be larger than all of them?
- Which tool from the lesson turns single counts into running totals?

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

These are the parts of `itertools` you'll meet most often. All of them give out values one at a time, so wrap them in `list(...)` to see them:

| Call | Gives |
|---|---|
| `groupby("aab")` | `a` with its two neighbors, then `b` |
| `pairwise([1, 4, 9])` | `(1, 4)`, `(4, 9)` |
| `chain([1, 2], [3])` | `1`, `2`, `3` |
| `islice(xs, 3)` | the first three items |
| `accumulate([1, 2, 3])` | the running totals `1`, `3`, `6` |
| `product("ab", [1, 2])` | every pair: `("a", 1)`, `("a", 2)`, `("b", 1)`, `("b", 2)` |
| `combinations("abc", 2)` | every choice of two: `("a", "b")`, `("a", "c")`, `("b", "c")` |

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
- In which order do the events have to be, so that everything that belongs together is next to each other?
- Inside one user's events, the question is always about the distance to the event before. Which function in the lesson has the same form?
- What do you have to know about the open session, to continue it or to close it?
- "More than `gap`": what happens at exactly `gap`?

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
- In which unit can you calculate without fractions? How do you get there from `"100.00"` without a float?
- `divmod` gives you two numbers for each team. What is each of them good for?
- How many cents are left over after rounding down? Can it be more than one per team?
- Hand out the rest by position, not by value. Which key puts the largest remainder first, and the lower index first on a tie?
- What does your output look like for 5 cents?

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
- Three steps: collect the samples per endpoint, find one value for each, rank. Which endpoints drop out, and after which step?
- Do the formula by hand for 100 samples and `p = 7`. Then let Python calculate it with `/` and `math.ceil`. What happens?
- The lesson has a way to round up with whole numbers only. What are `a` and `b` here?
- A rank counts from 1. And a position in a list?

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

## Calculate with dates
id: py_dates
minutes: 10
summary: Count days, move by a number of days, read and write dates, and know what a time zone changes.
concepts: datetime, date, timedelta, ISO 8601, time zones

A library book was due on 27 February, and today is 12 March. How many days is it late? You could count on your fingers, if you know how long February is this year. A program shouldn't: months have different lengths, and leap years make it worse. The module `datetime` knows the calendar:

```pycon
>>> from datetime import date, timedelta
>>> due = date(2026, 2, 27)
>>> late = date(2026, 3, 12) - due
>>> late.days
13
>>> due + timedelta(days=3)
datetime.date(2026, 3, 2)
```

The difference of two dates isn't a number but a **timedelta**, a span of time. These are the types:

| Type | Is | Example |
|---|---|---|
| `date` | a day | `date(2026, 3, 12)` |
| `datetime` | a day and a time | `datetime(2026, 3, 12, 14, 30)` |
| `timedelta` | a span, such as 3 days or 90 seconds | `timedelta(days=3)`, `timedelta(seconds=90)` |

And this is what you can do with a date `d`:

| You write | You get |
|---|---|
| `d.year`, `d.month`, `d.day` | its parts, as ints |
| `d2 - d1` | a `timedelta`; `.days` is the number of days, negative if `d2` is earlier |
| `d + timedelta(days=7)` | the date a week later |
| `d1 < d2` | is `d1` earlier? Also works with `sorted`, `min`, `max` |
| `d.weekday()` | 0 for Monday to 6 for Sunday |
| `d.replace(day=1)` | the same month, first day |
| `date.today()` | the current day |

There is no `timedelta(months=1)`, because "a month" isn't a fixed number of days. What is one month after 31 January? You have to decide that yourself.

**Dates as text.** Write them as year, month, day: `2026-03-12`. This form is an international standard, ISO 8601. Everybody reads it the same way, while `03/12/2026` is in March for some people and in December for others. As text, it even sorts correctly.

| You write | You get |
|---|---|
| `date.fromisoformat("2026-03-12")` | the date; a `ValueError` if there's no such day |
| `d.isoformat()` | `"2026-03-12"` |
| `f"{d:%d.%m.%Y}"` | `"12.03.2026"`, for people who want to see it that way |

```python
from datetime import date, datetime, timedelta, timezone


def days_late(due, today):
    late = date.fromisoformat(today) - date.fromisoformat(due)
    return max(late.days, 0)                    # early or on time: 0


assert days_late("2026-02-27", "2026-03-12") == 13
assert days_late("2028-02-27", "2028-03-12") == 14      # 2028 is a leap year
assert days_late("2026-03-12", "2026-03-01") == 0

try:
    date.fromisoformat("2026-02-30")
except ValueError:
    problem = "no such day"

order = datetime(2026, 3, 1, 23, 30, tzinfo=timezone.utc)
in_paris = order.astimezone(timezone(timedelta(hours=1)))
assert in_paris == order                        # the same moment ...
print(problem, "|", order.date(), in_paris.date())   # ... on two different days
```

The program prints `no such day | 2026-03-01 2026-03-02`.

**Time zones.** An order arrives half an hour before midnight in London. In Paris it's already the next day. So a time without a zone is only half of the information. Two rules avoid most trouble:

| Rule | You write |
|---|---|
| store and compare times in UTC, the world's common time | `datetime.now(timezone.utc)` |
| convert only when you show them to somebody | `t.astimezone(ZoneInfo("Europe/Paris"))` |

`ZoneInfo` comes from the module `zoneinfo` and knows the rules for summer time. The fixed distance of one hour in the program above doesn't.

As with the sliding window in chapter 5, `days_late` gets today's date as an argument. So you can test it for any day.

## Challenge: Who has to be reminded?
id: payment_reminders
difficulty: medium
minutes: 25
concepts: challenge, choose the method

A company wants to call the customers who owe it the most. `invoices` is a list of `[customer, amount, due]`, such as `["Ann", "19.99", "2026-01-31"]`. The amount is a text with euros and cents. `today` is a date in the same form.

An invoice is **overdue** if its due date is before today. For each customer with at least one overdue invoice, return `[customer, total, days]`:

- `total` is the sum of the overdue amounts plus the reminder fees, as a text with exactly two decimals.
- The fee is 1 percent of the amount for each **full 30 days** that the invoice is overdue. Round the fee of each invoice to whole cents, and round a half cent up.
- `days` is how many days the **oldest** overdue invoice is late.

Put the customer with the largest total first. For equal totals, go by name.

With today `"2026-03-02"`, the invoice above is 30 days late, and the fee is 0.20. The result is `[["Ann", "20.19", 30]]`.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `d.quantize(Decimal("0.01"), ROUND_HALF_UP)` | rounds a `Decimal` to two decimals, a half upwards; import both names from `decimal` |
| `f"{d:.2f}"` | works for a `Decimal` too |

### Hints
- Which modules of this chapter calculate with days, and which one with exact cents?
- Do one invoice on paper: how many days, how many full months of 30 days, which fee?
- What do you need to collect per customer?
- Does `"100.00"` come before `"20.19"`? As texts, and as amounts?

### Starter
```python
def solve(invoices, today):
    pass
```

### Solution
```python
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def solve(invoices, today):
    today = date.fromisoformat(today)
    totals = {}
    oldest = {}
    for customer, amount, due in invoices:
        days = (today - date.fromisoformat(due)).days
        if days <= 0:
            continue
        amount = Decimal(amount)
        fee = (amount * (days // 30) / 100).quantize(CENT, ROUND_HALF_UP)
        totals[customer] = totals.get(customer, Decimal(0)) + amount + fee
        oldest[customer] = max(oldest.get(customer, 0), days)
    ranking = sorted(totals, key=lambda customer: (-totals[customer], customer))
    return [[customer, f"{totals[customer]:.2f}", oldest[customer]] for customer in ranking]
```

### Tests
```python
solve([["Ann", "19.99", "2026-01-31"]], "2026-03-02") == [["Ann", "20.19", 30]]
solve([["Ann", "19.99", "2026-02-01"]], "2026-03-02") == [["Ann", "19.99", 29]]
solve([["Ann", "10.00", "2026-03-02"], ["Bob", "10.00", "2026-03-03"]], "2026-03-02") == []
solve([["Bob", "20.00", "2026-03-01"], ["Ann", "100.00", "2026-03-01"]], "2026-03-02") == [["Ann", "100.00", 1], ["Bob", "20.00", 1]]
solve([["Bob", "20.00", "2026-03-01"], ["Ann", "20.00", "2026-02-28"]], "2026-03-02") == [["Ann", "20.00", 2], ["Bob", "20.00", 1]]
solve([["Ann", "0.50", "2026-01-31"]], "2026-03-02") == [["Ann", "0.51", 30]]
solve([["Ann", "2.50", "2026-01-31"]], "2026-03-02") == [["Ann", "2.53", 30]]
solve([["Ann", "0.10", "2026-03-01"], ["Ann", "0.20", "2026-02-20"], ["Ann", "5.00", "2026-04-01"]], "2026-03-02") == [["Ann", "0.30", 10]]
solve([["Bob", "20.00", "2026-02-20"], ["Ann", "20.00", "2026-03-01"]], "2026-03-02") == [["Ann", "20.00", 1], ["Bob", "20.00", 10]]
solve([["Ann", "0.20", "2026-02-20"], ["Ann", "0.10", "2026-03-01"]], "2026-03-02") == [["Ann", "0.30", 10]]
solve([["Ann", "0.30", "2025-10-03"]], "2026-03-02") == [["Ann", "0.32", 150]]
solve([["Ann", "0.40", "2026-01-31"], ["Ann", "0.40", "2026-01-31"]], "2026-03-02") == [["Ann", "0.80", 30]]
solve([["Ann", "100.00", "2024-01-31"]], "2024-03-31") == [["Ann", "102.00", 60]]
solve([["Ann", "90071992547409.93", "2026-03-01"]], "2026-03-02") == [["Ann", "90071992547409.93", 1]]
solve([], "2026-03-02") == []
```

### Editorial
`date` counts the days, including leap years, and `Decimal` keeps the cents exact. A `float` can't store 0.10 exactly, and with half cents it's a matter of luck on which side you end up.

`quantize` without a rule rounds a half to the next **even** digit: 0.025 becomes 0.02. The task asks for up, so you have to say so.

Sort by the numbers, and turn them into texts at the very end. As texts, `"100.00"` comes before `"20.00"`, because the character `1` comes before `2`.

```python
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def solve(invoices, today):
    today = date.fromisoformat(today)
    totals = {}
    oldest = {}
    for customer, amount, due in invoices:
        days = (today - date.fromisoformat(due)).days
        if days <= 0:
            continue
        amount = Decimal(amount)
        fee = (amount * (days // 30) / 100).quantize(CENT, ROUND_HALF_UP)
        totals[customer] = totals.get(customer, Decimal(0)) + amount + fee
        oldest[customer] = max(oldest.get(customer, 0), days)
    ranking = sorted(totals, key=lambda customer: (-totals[customer], customer))
    return [[customer, f"{totals[customer]:.2f}", oldest[customer]] for customer in ranking]
```

## Review: The monthly payment
id: review_billing
difficulty: medium
minutes: 20
concepts: existing code, code review, AI-written code

A subscription is paid every month, on the day of the month on which it started. This was the task for an AI assistant:

> Write `payment_dates(start, count)`. `start` is a date such as `"2026-01-31"`. Return the dates of the next `count` payments after `start`, as a list of such texts. If a month doesn't have that day, the payment is on the **last day of that month**. The month after it goes back to the original day. If `count` is negative, raise a `ValueError`.

For `("2026-01-31", 3)`, the right answer is `["2026-02-28", "2026-03-31", "2026-04-30"]`.

The assistant's code is in the editor. For `("2026-01-15", 3)`, it gives the right answer. The assistant also wrote a test with exactly these values, and it passes. Find out for which starts it's wrong, and repair it.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `calendar.monthrange(2026, 2)[1]` | the number of days in February 2026, here 28 |
| `divmod(14, 12)` | `(1, 2)`: quotient and remainder in one step |

### Hints
- The test has one start date, in the middle of a month. Which starts would you try?
- Call it with a start on December 15, and one on January 31. What do you get?
- After February 28, which day does the code use for March? Where does it get that day from?
- Can you compute the third payment directly from `start`, without the second one?

### Starter
```python
from datetime import date


def payment_dates(start, count):
    """Return the next monthly payment dates, handling all edge cases."""
    current = date.fromisoformat(start)
    dates = []
    for _ in range(count):
        # Move to the next month, wrapping around at the end of the year
        month = current.month % 12 + 1
        day = current.day
        # Handle short months
        if month == 2 and day > 28:
            day = 28
        elif day > 30:
            day = 30
        current = current.replace(month=month, day=day)
        dates.append(current.isoformat())
    return dates
```

### Solution
```python
import calendar
from datetime import date


def payment_dates(start, count):
    """Return the next monthly payment dates after start."""
    if count < 0:
        raise ValueError(f"count must not be negative, got {count}")
    first = date.fromisoformat(start)
    dates = []
    for i in range(1, count + 1):
        years, month_index = divmod(first.month - 1 + i, 12)
        year, month = first.year + years, month_index + 1
        last_day = calendar.monthrange(year, month)[1]
        dates.append(date(year, month, min(first.day, last_day)).isoformat())
    return dates
```

### Files
```python file=problem.py
from datetime import date, timedelta

from gymkit.spec import Problem


def reference(start, count):
    if count < 0:
        return "ValueError"
    first = date.fromisoformat(start)
    out, month_start = [], first.replace(day=1)
    for _ in range(count):
        month_start = (month_start + timedelta(days=32)).replace(day=1)
        after = (month_start + timedelta(days=32)).replace(day=1)
        out.append(min(month_start + timedelta(days=first.day - 1), after - timedelta(days=1)).isoformat())
    return out


def call(module, args):
    try:
        return module.payment_dates(*args)
    except ValueError as e:
        return "ValueError" if args[1] < 0 else f"ValueError: {e}"


def cases():
    rows = [("2026-01-15", 3, "middle of the month"), ("2026-01-31", 3, "statement"), ("2026-11-15", 4, "over the new year"),
            ("2027-12-31", 4, "leap year"), ("2026-01-30", 14, "day 30"), ("2026-01-29", 26, "day 29"),
            ("2026-08-31", 12, "day 31 for a year"), ("2026-01-01", 0, "no payments"), ("2026-01-01", -1, "negative count")]
    return [{"start": s, "count": c, "_name": n} for s, c, n in rows]


def build():
    return Problem(slug="review_billing", title="Review: The monthly payment", difficulty="medium",
                   summary="existing code, code review, AI-written code", params=["start", "count"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
| Problem | Shows for |
|---|---|
| the year never changes | any start whose payments pass December |
| the last day of March is taken as 30 | starts on day 31 |
| February always has 28 days | leap years |
| after February, it stays on day 28 | starts on day 29, 30 and 31 |
| a negative count gives an empty list | `count` of -1 |

The fourth one is the interesting one. Each date is computed from the one before, and once the day is cut to 28, the original day is lost. Computing each date **from the start** avoids that, whatever comes in between.

The assistant's test proved nothing about these cases. When you get code together with tests, ask what the tests leave out. "Handling all edge cases" is a claim, and your first question should be: which ones?

```python
import calendar
from datetime import date


def payment_dates(start, count):
    """Return the next monthly payment dates after start."""
    if count < 0:
        raise ValueError(f"count must not be negative, got {count}")
    first = date.fromisoformat(start)
    dates = []
    for i in range(1, count + 1):
        years, month_index = divmod(first.month - 1 + i, 12)
        year, month = first.year + years, month_index + 1
        last_day = calendar.monthrange(year, month)[1]
        dates.append(date(year, month, min(first.day, last_day)).isoformat())
    return dates
```

# 10 · Project 1 · An expense tracker
Core project: build a command-line program in small parts, keep it in Git, test it with pytest and run it on your own computer.

## Set up a project and keep it in Git
id: py_git
minutes: 14
summary: Create a project folder with an environment, record each step with Git, and write the first module.
concepts: Git, commit, branch, project structure, virtual environment

> [!NOTE]
> After this chapter you can:
> - set up a project folder and record your work with Git
> - split a program into parts that calculate and parts that read and write
> - keep data in a file that survives a crash (lab *Store the expenses*)
> - format a report as an aligned table (lab *Report a month*)
> - write a command-line program with clear errors and exit codes, and test it (lab *The command line*)

So far you've solved single tasks. In this chapter you build a program that you can use every day. It notes what you spend and shows where your money went:

```text
$ python -m expenses add 12.50 food --note lunch
added 12.50 for food
$ python -m expenses report --month 2026-03
rent   1200.00
food     12.50
total  1212.50
```

You write its parts in three labs here. In the last lesson, you put them together on your own computer. If Python isn't installed there yet, the first lesson of the course shows how to do that.

**The folder.** Most Python projects look like this:

```text
expense-tracker/
├── expenses/          the package: your program
│   ├── __init__.py
│   └── money.py
├── tests/             the tests, one file per module
├── .venv/             the installed packages, never edited by hand
└── .gitignore         what Git should ignore
```

**What is Git for?** You change something, and an hour later nothing works any more. What did it look like before? People copy the folder to `project-old`, then to `project-old2`, and soon nobody knows which one is right. **Git** keeps every state you record, with a date and a message, in one folder. Such a recorded state is called a **commit**.

A change goes through three places:

```mermaid
flowchart LR
    A["Your files"] -->|"git add"| B["Selected for the next commit"]
    B -->|"git commit"| C["History"]
```

| You want to | Command |
|---|---|
| start a history in this folder | `git init -b main` |
| see what has changed | `git status`, and line by line `git diff` |
| select files for the next commit | `git add expenses tests` |
| record them | `git commit -m "Parse amounts"` |
| see the history | `git log --oneline` |
| throw away the changes in a file since the last commit | `git restore expenses/money.py` |
| try something without touching the main line | `git switch -c try-colors` |
| go back to the main line, and take over what you tried | `git switch main`, then `git merge try-colors` |

`git restore` can't be undone, because the thrown-away lines were never recorded. So commit often: each time a small step works.

A good message completes the sentence "This commit will …": *Refuse negative amounts*, and not *changes* or *fix*.

**What doesn't belong into Git?** Everything that can be made again, such as `.venv`, and everything private, such as your expenses, passwords and keys. A key that was committed once stays in the history, even if you delete the file afterwards. The file `.gitignore` lists what Git should leave alone:

```text
.venv/
__pycache__/
*.jsonl
```

**The first module.** Every amount in the program is a number of whole cents, as you did it in the lab *Split a bill*. People type euros. So one small module translates between the two, and nothing else in the program knows about it:

```python
def parse_amount(text):
    """'12.50' -> 1250. Raises ValueError for anything that isn't a positive amount."""
    euros, dot, cents = text.partition(".")
    if dot == "":
        cents = "00"
    digits = euros + cents
    if len(cents) != 2 or euros == "" or not (digits.isascii() and digits.isdigit()):
        raise ValueError(f"not an amount: {text!r}, use for example 12.50")
    if int(digits) == 0:
        raise ValueError("the amount must be more than 0")
    return int(digits)


def format_amount(cents):
    """1250 -> '12.50'"""
    return f"{cents // 100}.{cents % 100:02}"


assert parse_amount("3") == 300
assert format_amount(5) == "0.05"
try:
    parse_amount("12.5")
except ValueError as e:
    print(e)
```

The program prints `not an amount: '12.5', use for example 12.50`.

Why refuse `12.5`? It could mean 12.50, or somebody forgot a digit. When money is involved, asking again is better than guessing. And the message shows what a right answer looks like.

`isdigit` alone accepts characters such as `²`, and `int` fails on them. `isascii` keeps them out.

Next, the expenses need a place where they stay after the program has ended.

## Keep data as JSON
id: py_json
minutes: 10
summary: Turn dicts and lists into text and back, and check what you read before you trust it.
concepts: json, dumps, loads, validation, JSON lines

An expense is a dict in your program. When the program ends, it's gone, and a file can hold only text. So you need a way to write a dict as text, and to get the same dict back tomorrow.

The usual form is **JSON**. It looks almost like Python, and nearly every language can read it. That's why web services use it too:

```pycon
>>> import json
>>> text = json.dumps({"name": "tea", "cents": 300, "note": None})
>>> text
'{"name": "tea", "cents": 300, "note": null}'
>>> json.loads(text)["cents"]
300
```

| You write | From | To |
|---|---|---|
| `json.dumps(value)` | a value | text; the `s` stands for "string" |
| `json.loads(text)` | text | a value |
| `json.dump(value, f)`, `json.load(f)` | the same | with an open file instead of a string |

Not everything survives the trip:

| In Python | In JSON | You get back |
|---|---|---|
| dict | `{"tea": 3}` | a dict, but all its keys are strings: `{1: "a"}` becomes `{"1": "a"}` |
| list | `[1, 2]` | a list |
| tuple | `[1, 2]` | a **list** |
| `True`, `False`, `None` | `true`, `false`, `null` | the same values |
| a set, a date, a `Decimal` | | a `TypeError`: turn it into a list or a text first |

**Letters such as é.** By default, `dumps` writes them in a coded form that works everywhere and that nobody can read. With `ensure_ascii=False` they stay as they are. Then the file has to be UTF-8, and you say that in `open` anyway.

**Reading is the hard part.** Your program didn't necessarily write what it reads. The last line may be cut off, or somebody changed the file by hand. Two different things can be wrong:

| Text | Problem | How you notice |
|---|---|---|
| `{"x": 1, "y"` | it isn't JSON | `json.loads` raises a `json.JSONDecodeError`, a kind of `ValueError` |
| `17` or `[]` | it's JSON, but not what you expected | nobody tells you, so **check it** |

This program reads points, each with the whole numbers `x` and `y`:

```python
import json


def read_point(line):
    """The point as a tuple, or None if the line holds anything else."""
    try:
        value = json.loads(line)
    except json.JSONDecodeError:
        return None                             # not JSON at all
    if not isinstance(value, dict):
        return None                             # JSON, but a list or a number
    x, y = value.get("x"), value.get("y")       # None if the key is missing
    if type(x) is not int or type(y) is not int:
        return None
    return x, y


assert read_point('{"x": 1, "y": 2}') == (1, 2)
assert read_point('{"x": 1, "y"') is None       # cut off
assert read_point("[1, 2]") is None
assert read_point('{"x": 1}') is None
assert read_point('{"x": 1, "y": true}') is None

saved = json.dumps({"city": "Orléans"}, ensure_ascii=False)
print(saved, json.loads(saved)["city"])
```

The program prints `{"city": "Orléans"} Orléans`.

Why `type(x) is not int` and not `isinstance`? In Python, `True` counts as a kind of int, so `isinstance(True, int)` is `True`. `type` gives the exact type and tells them apart.

**One value per line.** If a file holds one large JSON list, you have to write all of it again to add an item. So programs that only add something at the end write one JSON value per line, called **JSON Lines**. By default `dumps` never puts a line end into its text, so each line is complete. You read such a file line by line, as in chapter 6, and call `loads` for each.

## Store the expenses
id: expense_storage
difficulty: medium
minutes: 25
concepts: files, JSON, validation, logging

The program ends after each command, so the expenses have to be in a file. The simplest format that works well is one JSON object per line:

```text
{"date": "2026-03-01", "cents": 1250, "category": "food", "note": "lunch"}
{"date": "2026-03-02", "cents": 120000, "category": "rent", "note": ""}
```

To add an expense, you write one line at the end. The older lines aren't touched, so a crash can damage only the last one.

Write two functions:

- `add_expense(path, expense)` adds the expense as the last line of the file and creates the file if there is none. Letters such as `é` stay readable in the file. If `expense` isn't valid, raise a `ValueError` and leave the file as it is.
- `load_expenses(path)` returns the list of the valid expenses, in the order of the file. If there is no file, the list is empty. For each line that isn't a valid expense, log a **warning** that contains the line's number, counting from 1, and skip the line.

An expense is valid if it's a dict with these four entries. Other entries are allowed.

| Entry | Type |
|---|---|
| `date`, `category`, `note` | `str` |
| `cents` | `int`, and not `True` or `False` |

The files are in UTF-8. Use the `log` from the starter: `log.warning("line %d is damaged", number)`.

### Hints
- Which mode of `open` writes at the end of a file, and creates it if needed?
- What can `json.loads` do with a damaged line? And what does it do with a line such as `[]` or `17`, which is correct JSON but no expense?
- Both functions need to know whether something is a valid expense. Write that once.
- `isinstance(True, int)` is `True`. How do you ask for exactly `int`?

### Starter
```python
import json
import logging

log = logging.getLogger("expenses")


def load_expenses(path):
    pass


def add_expense(path, expense):
    pass
```

### Solution
```python
import json
import logging

log = logging.getLogger("expenses")
FIELDS = {"date": str, "cents": int, "category": str, "note": str}


def is_expense(value):
    return isinstance(value, dict) and all(type(value.get(name)) is kind for name, kind in FIELDS.items())


def load_expenses(path):
    expenses = []
    try:
        with open(path, encoding="utf-8") as f:
            for number, line in enumerate(f, 1):
                try:
                    expense = json.loads(line)
                except json.JSONDecodeError:
                    expense = None
                if is_expense(expense):
                    expenses.append(expense)
                else:
                    log.warning("line %d is damaged, skipping it", number)
    except FileNotFoundError:
        pass                                    # nothing noted yet
    return expenses


def add_expense(path, expense):
    if not is_expense(expense):
        raise ValueError(f"not an expense: {expense!r}")
    line = json.dumps(expense, ensure_ascii=False)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
```

### Files
```python file=problem.py
import json
import logging
import os
import re
import tempfile

from gymkit.spec import Problem

KINDS = {"date": str, "cents": int, "category": str, "note": str}


def valid(x):
    return isinstance(x, dict) and set(KINDS) <= set(x) and not any(type(x[k]) is not t for k, t in KINDS.items())


def parsed(line):
    try:
        return json.loads(line)
    except ValueError:
        return None


def reference(text, ops):
    lines = None if text is None else text.splitlines()
    out = []
    for op, *arg in ops:
        if op == "add":
            if valid(arg[0]):
                lines = (lines or []) + [json.dumps(arg[0], ensure_ascii=False)]
                out.append("added")
            else:
                out.append("ValueError")
        else:
            rows = [parsed(line) for line in lines or []]
            out.append([[r for r in rows if valid(r)], [i for i, r in enumerate(rows, 1) if not valid(r)]])
    return [out, lines]


class Collect(logging.Handler):
    def __init__(self):
        super().__init__()
        self.numbers = []

    def emit(self, record):
        if record.levelno == logging.WARNING:
            found = re.findall(r"\d+", record.getMessage())
            self.numbers.append(int(found[-1]) if found else None)


def call(module, args):
    text, ops = args
    out, root = [], logging.getLogger()
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "expenses")
        if text is not None:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        for op, *arg in ops:
            handler = Collect()
            root.addHandler(handler)
            try:
                if op == "add":
                    module.add_expense(path, arg[0])
                    out.append("added")
                else:
                    out.append([module.load_expenses(path), handler.numbers])
            except ValueError as e:
                out.append(type(e).__name__)
            finally:
                root.removeHandler(handler)
        lines = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
    return [out, lines]


def cases():
    tea = {"date": "2026-03-01", "cents": 300, "category": "food", "note": "thé"}
    rent = {"date": "2026-03-02", "cents": 120000, "category": "rent", "note": "", "paid by": "Ann"}
    good = json.dumps(tea)
    load, add = ["load"], lambda e: ["add", e]
    rows = [
        (None, [load, add(tea), load, add(rent), load], "from nothing"),
        (good + "\n", [add(rent), load], "an existing file"),
        (good + "\n" + good[:30] + "\n" + good + "\n", [load], "a damaged line"),
        (good + "\n[]\n17\nnull\n\n" + good + "\n", [load], "JSON, but no expense"),
        (json.dumps({**tea, "cents": True}) + "\n" + json.dumps({**tea, "cents": 3.5}) + "\n" + json.dumps({**tea, "note": None}) + "\n", [load], "wrong types"),
        (None, [add({"cents": 3}), add({**tea, "cents": "300"}), add({**tea, "cents": False}), load], "refusing expenses"),
        (None, [add({**tea, "note": "two\nlines"}), load], "a note with two lines"),
        (good + "\n", [add({**tea, "date": 5}), load], "a refused expense changes nothing"),
    ]
    return [{"text": t, "ops": o, "_name": n} for t, o, n in rows]


def build():
    return Problem(slug="expense_storage", title="Store the expenses", difficulty="medium",
                   summary="files, JSON, validation, logging", params=["text", "ops"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`is_expense` is the guard at both doors: nothing invalid gets into the file, and nothing invalid gets out of it. `type(...) is int` refuses `True`, and `value.get(name)` gives `None` for a missing entry, which is never the right type.

Reading a damaged file has three possible answers:

| Answer | Consequence |
|---|---|
| stop with an error | one bad line, and none of your expenses can be read |
| skip the line and say nothing | the total is wrong, and nobody knows |
| skip it **and warn** | you see the rest, and you know where to look |

A line break inside a note is no problem. JSON writes it as `\n`, two characters, so an expense always stays on one line.

```python
import json
import logging

log = logging.getLogger("expenses")
FIELDS = {"date": str, "cents": int, "category": str, "note": str}


def is_expense(value):
    return isinstance(value, dict) and all(type(value.get(name)) is kind for name, kind in FIELDS.items())


def load_expenses(path):
    expenses = []
    try:
        with open(path, encoding="utf-8") as f:
            for number, line in enumerate(f, 1):
                try:
                    expense = json.loads(line)
                except json.JSONDecodeError:
                    expense = None
                if is_expense(expense):
                    expenses.append(expense)
                else:
                    log.warning("line %d is damaged, skipping it", number)
    except FileNotFoundError:
        pass                                    # nothing noted yet
    return expenses


def add_expense(path, expense):
    if not is_expense(expense):
        raise ValueError(f"not an expense: {expense!r}")
    line = json.dumps(expense, ensure_ascii=False)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
```

## Separate calculating from reading and writing
id: py_layers
minutes: 11
summary: Keep files, the clock and printing at the edge of a program, so that the middle is easy to test.
concepts: program structure, pure functions, logging, testing

Here is a first version of the monthly report. It works:

```text
def report():
    month = date.today().isoformat()[:7]
    total = 0
    for line in open("expenses.jsonl"):
        expense = json.loads(line)
        if expense["date"].startswith(month):
            total += expense["cents"]
    print("total", total / 100)
```

Now write a test for it. You'd have to create a file called `expenses.jsonl` in the right folder, change it each month because the function looks at the clock, and catch what it prints. And if you want the report on a web page, you have to write it again.

The function does two kinds of work at once. Separate them:

| Kind of work | Examples | How you test it |
|---|---|---|
| **Calculating**: the result depends only on the arguments | add up, sort, format | call it, compare the result |
| **Talking to the outside**: files, clock, screen, network | `open`, `date.today()`, `print` | with real files in a temporary folder, a few tests |

Functions of the first kind are called **pure**. Put as much as possible into them, and leave only a thin layer at the edge that reads, calls them, and prints:

```mermaid
flowchart LR
    F["storage.py<br/>the file"] --> R["report.py<br/>calculates"]
    A["cli.py<br/>the command line"] --> R
    R --> S["the lines to print"]
```

```python
def month_total(expenses, month):
    """Pure: the same arguments always give the same result."""
    return sum(e["cents"] for e in expenses if e["date"].startswith(month + "-"))


def show_total(load, month, write=print):
    """The edge: gets the data, calls the pure part and shows the result."""
    write(f"{month}: {month_total(load(), month)} cents")


march = [{"date": "2026-03-01", "cents": 300}, {"date": "2026-03-31", "cents": 200},
         {"date": "2026-04-01", "cents": 999}]
assert month_total(march, "2026-03") == 500     # no file, no clock, no screen
assert month_total([], "2026-03") == 0
show_total(lambda: march, "2026-04")
```

The program prints `2026-04: 999 cents`.

The pure function gets the month as an argument. Who decides that it's the current month? The edge does. The same goes for files: `month_total` gets a list and doesn't know where it came from.

**Printing or logging?** Your program now has three ways to say something. Each has its own reader:

| Tool | Reader | Example |
|---|---|---|
| `return` | the rest of your program, and the tests | the lines of the report |
| `print`, in the edge only | the user | the report on the screen |
| `logging` | whoever looks for a problem | `line 7 is damaged` |

In each module, write `log = logging.getLogger(__name__)` once at the top, and use `log.warning(...)`. Which messages are shown is decided in one place, when the program starts, with `logging.basicConfig(level=...)`. Never put passwords, keys or private data into a log. Logs are copied to many places and are read by many people.

## Report a month
id: expense_report
difficulty: medium
minutes: 20
concepts: grouping, sorting, formatting

Write the pure function `month_report(expenses, month)`. It returns the report as a list of lines, without printing them. `month` is a text such as `"2026-03"`, and each expense is a dict as in the lab before.

```text
rent   1200.00
food     12.75
fun       9.00
total  1221.75
```

- One line for each category of this month: its name and its total. The largest total comes first. For equal totals, go by name.
- The last line has the name `total` and the sum of all.
- All names are filled up with spaces to the length of the **longest name** in the report, `total` included. Then come **two spaces**. The amounts are aligned on the right, to the width of the **longest amount** in the report.
- Without any expense in that month, return `["No expenses in 2026-03"]`.

### Hints
- Which three steps does the report have? Give each a line or two: collect, sort, format.
- You need the widths **before** you format the first line. What do you have to know for that?
- In an f-string, `{name:<10}` fills up to 10 characters on the right. Instead of the 10, you can write a variable in braces: `{name:<{width}}`.
- `"2026-1"` and `"2026-12-05"`: does `startswith` do what you want?

### Starter
```python
def format_amount(cents):
    """1250 -> '12.50'"""
    return f"{cents // 100}.{cents % 100:02}"


def month_report(expenses, month):
    pass
```

### Solution
```python
from collections import Counter


def format_amount(cents):
    """1250 -> '12.50'"""
    return f"{cents // 100}.{cents % 100:02}"


def month_report(expenses, month):
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]

    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0]))
    rows.append(("total", sum(totals.values())))
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(expenses, month):
    sums = {}
    for date, cents, category in expenses:
        if date[:7] == month:
            sums[category] = sums.get(category, 0) + cents
    if not sums:
        return ["No expenses in " + month]
    order = sorted(sorted(sums), key=lambda c: sums[c], reverse=True)
    table = [(c, "%d.%02d" % divmod(sums[c], 100)) for c in order] + [("total", "%d.%02d" % divmod(sum(sums.values()), 100))]
    left, right = max(len(n) for n, _ in table), max(len(a) for _, a in table)
    return [n + " " * (left - len(n) + 2 + right - len(a)) + a for n, a in table]


def call(module, args):
    expenses, month = args
    return module.month_report([{"date": d, "cents": c, "category": k, "note": ""} for d, c, k in expenses], month)


def cases():
    rows = [
        ([["2026-03-01", 475, "food"], ["2026-03-31", 120000, "rent"], ["2026-03-09", 800, "food"], ["2026-03-09", 900, "fun"]], "2026-03", "statement"),
        ([["2026-03-01", 5, "groceries"]], "2026-03", "a long name"),
        ([["2026-03-01", 100, "tea"], ["2026-03-01", 100, "bus"], ["2026-03-02", 100, "art"]], "2026-03", "equal totals"),
        ([["2026-02-28", 100, "tea"], ["2026-04-01", 100, "bus"], ["2025-03-01", 100, "art"]], "2026-03", "other months"),
        ([], "2026-03", "nothing at all"),
        ([["2026-03-01", 99999, "a"], ["2026-03-01", 1, "b"]], "2026-03", "the total is the longest amount"),
        ([["2026-03-01", 5, "total"], ["2026-03-01", 7, "x"]], "2026-03", "a category called total"),
    ]
    return [{"expenses": e, "month": m, "_name": n} for e, m, n in rows]


def build():
    return Problem(slug="expense_report", title="Report a month", difficulty="medium",
                   summary="grouping, sorting, formatting", params=["expenses", "month"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Collect, sort, format. The line for the total is added to the rows **before** the widths are computed, so it's treated like all others. If you add it afterwards, a total that is longer than each single amount breaks the alignment.

The function returns lines and prints nothing. The test compares two lists, and a web page or an e-mail could use the same function.

```python
from collections import Counter


def format_amount(cents):
    """1250 -> '12.50'"""
    return f"{cents // 100}.{cents % 100:02}"


def month_report(expenses, month):
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]

    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0]))
    rows.append(("total", sum(totals.values())))
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]
```

## Test a command-line program
id: py_cli_testing
minutes: 11
summary: Give a program subcommands, let main return the exit code, and test it with temporary files.
concepts: argparse, subcommands, exit codes, capsys, fixtures

Programs such as `git` have commands of their own, each with its own options: `git add`, `git log`. In `argparse`, they are called **subcommands**:

```pycon
>>> import argparse
>>> parser = argparse.ArgumentParser(prog="notes")
>>> commands = parser.add_subparsers(dest="command", required=True)
>>> add = commands.add_parser("add")
>>> _ = add.add_argument("text")
>>> _ = commands.add_parser("list")
>>> parser.parse_args(["add", "buy tea"])
Namespace(command='add', text='buy tea')
```

`dest="command"` says under which name you find out which one was chosen.

**What can go wrong?** Two kinds of mistakes need two kinds of answers:

| Mistake | Who finds it | What the user should see | Exit code |
|---|---|---|---|
| unknown option, missing argument | `argparse` | how the command is used | 2 |
| wrong amount, file can't be written | your code, as an exception | one line that says what's wrong | 1 |
| a bug in your program | nobody expected it | the traceback, because it helps to repair it | 1 |

So `main` catches the exceptions that a user can cause, and no others. A user who types `3,00` for an amount shouldn't have to read a traceback.

```python
import argparse
import contextlib
import io
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(prog="notes")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("text")
    args = parser.parse_args(argv)
    try:
        if args.text.strip() == "":
            raise ValueError("a note needs some text")
        print("noted:", args.text)
    except ValueError as e:
        print(f"notes: {e}", file=sys.stderr)
        return 1
    return 0


def run(*words):
    """Call the program like a user would, and collect everything it does."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(words))
    return code, out.getvalue(), err.getvalue()


assert run("add", "buy tea") == (0, "noted: buy tea\n", "")
print(run("add", " "))
```

The program prints `(1, '', 'notes: a note needs some text\n')`.

The test calls `main` with a list of words, as if they had been typed. It checks all three things that a program gives back: the exit code, stdout and stderr.

**With pytest** you don't have to write `run` yourself. A test can ask for tools by naming them as parameters. They are called **fixtures**:

| Fixture | Gives you |
|---|---|
| `tmp_path` | an empty folder, a new one for each test |
| `capsys` | `out, err = capsys.readouterr()`: what was printed since the last call |
| `caplog` | `caplog.text`: what was logged |
| `monkeypatch` | changes something for one test, such as `monkeypatch.setenv("LANG", "C")` |

```text
def test_an_empty_note_is_refused(capsys):
    code = main(["add", " "])
    out, err = capsys.readouterr()
    assert code == 1 and out == "" and "needs some text" in err
```

You can write your own fixture as well. It's a function with `@pytest.fixture` above it, and what it returns is given to each test that names it. In the last lesson of this chapter, there is one.

Never let tests use your real files. A test that adds an expense to your own list each time it runs is worse than no test.

## The command line
id: expense_cli
difficulty: medium
minutes: 25
concepts: argparse, exit codes, stderr, error handling

Connect the parts. The four functions from the labs before are in the editor. Write `main(argv)`:

| Command | Effect |
|---|---|
| `add AMOUNT CATEGORY` | stores the expense, prints `added 12.50 for food` |
| `report` | prints the lines of the report |

| Option | For | Default |
|---|---|---|
| `--file FILE` | both, written **before** the command | `expenses.jsonl` |
| `--date DATE` | `add` | today, such as `2026-03-01` |
| `--note TEXT` | `add` | an empty text |
| `--month MONTH` | `report` | this month, such as `2026-03` |

- Return 0 if it worked.
- For a wrong amount, date or month, or a file that can't be read or written, print one line to **stderr** that begins with `expenses: `, print nothing to stdout, and return 1. An `add` that fails changes nothing in the file.
- For a missing or unknown command, `argparse` does the right thing by itself.

`2026-02-30` is a wrong date, and so is `2026-3-1`.

### Hints
- Write the parser first, and print what `parse_args` returns for `["--file", "x", "add", "3", "tea"]`.
- Which function from chapter 9 raises a `ValueError` for `2026-02-30`? How could you use it to check a month as well?
- Which exceptions can a user cause? A missing folder raises a `FileNotFoundError`, which is one kind of `OSError`.
- Do you print "added" before or after the expense is in the file?

### Starter
```python
import argparse
import json
import sys
from collections import Counter
from datetime import date


def parse_amount(text):
    euros, dot, cents = text.partition(".")
    if dot == "":
        cents = "00"
    digits = euros + cents
    if len(cents) != 2 or euros == "" or not (digits.isascii() and digits.isdigit()) or int(digits) == 0:
        raise ValueError(f"not an amount: {text!r}, use for example 12.50")
    return int(digits)


def format_amount(cents):
    return f"{cents // 100}.{cents % 100:02}"


def load_expenses(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f]
    except FileNotFoundError:
        return []


def add_expense(path, expense):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(expense, ensure_ascii=False) + "\n")


def month_report(expenses, month):
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]
    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0])) + [("total", sum(totals.values()))]
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]


def main(argv=None):
    pass
```

### Solution
```python
import argparse
import json
import sys
from collections import Counter
from datetime import date


def parse_amount(text):
    euros, dot, cents = text.partition(".")
    if dot == "":
        cents = "00"
    digits = euros + cents
    if len(cents) != 2 or euros == "" or not (digits.isascii() and digits.isdigit()) or int(digits) == 0:
        raise ValueError(f"not an amount: {text!r}, use for example 12.50")
    return int(digits)


def format_amount(cents):
    return f"{cents // 100}.{cents % 100:02}"


def load_expenses(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f]
    except FileNotFoundError:
        return []


def add_expense(path, expense):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(expense, ensure_ascii=False) + "\n")


def month_report(expenses, month):
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]
    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0])) + [("total", sum(totals.values()))]
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]


def build_parser():
    parser = argparse.ArgumentParser(prog="expenses")
    parser.add_argument("--file", default="expenses.jsonl")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="note an expense")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("--date", default=date.today().isoformat())
    add.add_argument("--note", default="")

    report = commands.add_parser("report", help="show a month by category")
    report.add_argument("--month", default=date.today().isoformat()[:7])
    return parser


def check_date(text):
    """Accept 2026-03-01 and nothing else: newer Pythons also read 20260301."""
    if len(text) != 10:
        raise ValueError(f"not a date: {text!r}, use for example 2026-03-01")
    date.fromisoformat(text)


def run(args):
    if args.command == "add":
        cents = parse_amount(args.amount)
        check_date(args.date)
        add_expense(args.file, {"date": args.date, "cents": cents, "category": args.category, "note": args.note})
        print(f"added {format_amount(cents)} for {args.category}")
    else:
        check_date(args.month + "-01")
        for line in month_report(load_expenses(args.file), args.month):
            print(line)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except (ValueError, OSError) as e:
        print(f"expenses: {e}", file=sys.stderr)
        return 1
    return 0
```

### Files
```python file=problem.py
import contextlib
import io
import json
import os
import re
import tempfile
from datetime import date

from gymkit.spec import Problem


def good_day(text):
    try:
        y, m, d = re.fullmatch(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", text).groups()
        date(int(y), int(m), int(d))
        return True
    except (AttributeError, ValueError):
        return False


def table(rows, month):
    sums = {}
    for r in rows:
        if r["date"][:7] == month:
            sums[r["category"]] = sums.get(r["category"], 0) + r["cents"]
    if not sums:
        return f"No expenses in {month}\n"
    lines = sorted(sums.items(), key=lambda x: (-x[1], x[0])) + [("total", sum(sums.values()))]
    texts = [(n, f"{c / 100:.2f}") for n, c in lines]
    w, v = max(len(n) for n, _ in texts), max(len(a) for _, a in texts)
    return "".join(f"{n.ljust(w)}  {a.rjust(v)}\n" for n, a in texts)


def reference(commands):
    today, stored, out = date.today().isoformat(), [], []
    for c in commands:
        kind = c["do"]
        if kind == "usage":
            out.append(["SystemExit 2", "", True])
        elif c.get("bad file"):
            out.append([1, "", True])
        elif kind == "add":
            day = c.get("date", today)
            if not re.fullmatch(r"[0-9]+(\.[0-9]{2})?", c["amount"]) or not float(c["amount"]) or not good_day(day):
                out.append([1, "", True])
                continue
            cents = round(float(c["amount"]) * 100)
            stored.append({"date": day, "cents": cents, "category": c["category"], "note": c.get("note", "")})
            out.append([0, f"added {cents / 100:.2f} for {c['category']}\n", False])
        else:
            month = c.get("month", today[:7])
            out.append([0, table(stored, month), False] if good_day(month + "-01") else [1, "", True])
    return [out, stored]


def words(c, path):
    if c["do"] == "usage":
        return c["words"]
    out = ["--file", os.path.join(os.path.dirname(path), "no", "such", "folder") if c.get("bad file") else path, c["do"]]
    if c["do"] == "add":
        out += [c["amount"], c["category"]]
    for option in ("date", "note", "month"):
        if option in c:
            out += ["--" + option, c[option]]
    return out


def call(module, args):
    results = []
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "e.jsonl")
        for c in args[0]:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    code = module.main(words(c, path))
                except SystemExit as e:
                    code = f"SystemExit {e.code}"
            complaint = err.getvalue()
            if code == 1 and not re.fullmatch(r"expenses: .+\n", complaint):
                complaint = ""                  # exactly one line, with the program's name
            results.append([code, out.getvalue(), bool(complaint)])
        stored = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                stored = [json.loads(line) for line in f]
    return [results, stored]


def cases():
    def add(amount, category="food", **options):
        return {"do": "add", "amount": amount, "category": category, **options}

    def report(**options):
        return {"do": "report", **options}

    march = {"date": "2026-03-01"}
    rows = [
        ([add("12.50", **march, note="lunch"), add("1200", "rent", **march), report(month="2026-03")], "add and report"),
        ([add("3"), report()], "today and this month"),
        ([report(month="2026-03")], "nothing stored yet"),
        ([add("3,00", **march), add("0", **march), add("x", **march), report(month="2026-03")], "wrong amounts"),
        ([add("3", date="2026-02-30"), add("3", date="2026-3-1"), add("3", date="today"), report(month="2026-03")], "wrong dates"),
        ([report(month="march"), report(month="2026-13"), report(month="")], "wrong months"),
        ([{**add("3", **march), "bad file": True}], "a folder that doesn't exist"),
        ([{"do": "usage", "words": []}, {"do": "usage", "words": ["remove"]}, {"do": "usage", "words": ["add", "3"]}], "wrong use"),
    ]
    return [{"commands": c, "_name": n} for c, n in rows]


def build():
    return Problem(slug="expense_cli", title="The command line", difficulty="medium",
                   summary="argparse, exit codes, stderr, error handling", params=["commands"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`main` is short: read the words, run the command, translate exceptions into one line and an exit code. `run` knows nothing about exit codes, and the functions below it know nothing about the command line.

`except (ValueError, OSError)` catches what a user can cause. If you write `except Exception`, a typo in your own code would look like a user's mistake, `expenses: 'catgory'`, and you'd search for a long time.

Everything is checked before the file is written, and "added" is printed when it's really there.

For the month, you don't need a second check: `month + "-01"` must be a valid date.

```python
import argparse
import json
import sys
from collections import Counter
from datetime import date


def parse_amount(text):
    euros, dot, cents = text.partition(".")
    if dot == "":
        cents = "00"
    digits = euros + cents
    if len(cents) != 2 or euros == "" or not (digits.isascii() and digits.isdigit()) or int(digits) == 0:
        raise ValueError(f"not an amount: {text!r}, use for example 12.50")
    return int(digits)


def format_amount(cents):
    return f"{cents // 100}.{cents % 100:02}"


def load_expenses(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f]
    except FileNotFoundError:
        return []


def add_expense(path, expense):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(expense, ensure_ascii=False) + "\n")


def month_report(expenses, month):
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]
    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0])) + [("total", sum(totals.values()))]
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]


def build_parser():
    parser = argparse.ArgumentParser(prog="expenses")
    parser.add_argument("--file", default="expenses.jsonl")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="note an expense")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("--date", default=date.today().isoformat())
    add.add_argument("--note", default="")

    report = commands.add_parser("report", help="show a month by category")
    report.add_argument("--month", default=date.today().isoformat()[:7])
    return parser


def check_date(text):
    """Accept 2026-03-01 and nothing else: newer Pythons also read 20260301."""
    if len(text) != 10:
        raise ValueError(f"not a date: {text!r}, use for example 2026-03-01")
    date.fromisoformat(text)


def run(args):
    if args.command == "add":
        cents = parse_amount(args.amount)
        check_date(args.date)
        add_expense(args.file, {"date": args.date, "cents": cents, "category": args.category, "note": args.note})
        print(f"added {format_amount(cents)} for {args.category}")
    else:
        check_date(args.month + "-01")
        for line in month_report(load_expenses(args.file), args.month):
            print(line)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except (ValueError, OSError) as e:
        print(f"expenses: {e}", file=sys.stderr)
        return 1
    return 0
```

## Put the tracker together
id: py_expense_app
minutes: 25
summary: Assemble the program on your own computer, run its tests, use it, and record it in Git.
concepts: packages, pytest, Git, project

You have all the parts. Now they become a program on your computer. Open a terminal and create the project. On Windows, use the commands for the environment from the lesson *Modules, packages and environments*:

```sh
mkdir expense-tracker
cd expense-tracker
git init -b main
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
mkdir expenses tests
```

Then create these files. The first line of each block is a comment with its name. You know most of the content from the labs, so take your own versions where you like them better.

```text
# .gitignore
.venv/
__pycache__/
*.jsonl
```

```text
# expenses/__init__.py
"""A small expense tracker for the command line."""
```

```text
# expenses/money.py
"""Amounts are whole cents everywhere in the program. Only this file knows about euros."""


def parse_amount(text):
    """'12.50' -> 1250. Raises ValueError for anything that isn't a positive amount."""
    euros, dot, cents = text.partition(".")
    if dot == "":
        cents = "00"
    digits = euros + cents
    if len(cents) != 2 or euros == "" or not (digits.isascii() and digits.isdigit()):
        raise ValueError(f"not an amount: {text!r}, use for example 12.50")
    if int(digits) == 0:
        raise ValueError("the amount must be more than 0")
    return int(digits)


def format_amount(cents):
    """1250 -> '12.50'"""
    return f"{cents // 100}.{cents % 100:02}"
```

```text
# expenses/storage.py
"""One expense per line, as JSON. This is the only file that touches the disk."""

import json
import logging

log = logging.getLogger(__name__)
FIELDS = {"date": str, "cents": int, "category": str, "note": str}


def is_expense(value):
    return isinstance(value, dict) and all(type(value.get(name)) is kind for name, kind in FIELDS.items())


def load_expenses(path):
    expenses = []
    try:
        with open(path, encoding="utf-8") as f:
            for number, line in enumerate(f, 1):
                try:
                    expense = json.loads(line)
                except json.JSONDecodeError:
                    expense = None
                if is_expense(expense):
                    expenses.append(expense)
                else:
                    log.warning("%s:%d is damaged, skipping it", path, number)
    except FileNotFoundError:
        log.info("%s doesn't exist yet", path)
    return expenses


def add_expense(path, expense):
    if not is_expense(expense):
        raise ValueError(f"not an expense: {expense!r}")
    line = json.dumps(expense, ensure_ascii=False)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")
```

```text
# expenses/report.py
"""Calculates and formats. No files, no printing, so it's easy to test."""

from collections import Counter

from expenses.money import format_amount


def month_report(expenses, month):
    """The lines of the report for a month such as '2026-03'."""
    totals = Counter()
    for expense in expenses:
        if expense["date"].startswith(month + "-"):
            totals[expense["category"]] += expense["cents"]
    if not totals:
        return [f"No expenses in {month}"]

    rows = sorted(totals.items(), key=lambda row: (-row[1], row[0]))
    rows.append(("total", sum(totals.values())))
    names = max(len(name) for name, _ in rows)
    amounts = max(len(format_amount(cents)) for _, cents in rows)
    return [f"{name:<{names}}  {format_amount(cents):>{amounts}}" for name, cents in rows]
```

```text
# expenses/cli.py
"""Reads the command line and connects the other parts."""

import argparse
import logging
import os
import sys
from datetime import date

from expenses.money import format_amount, parse_amount
from expenses.report import month_report
from expenses.storage import add_expense, load_expenses


def build_parser():
    parser = argparse.ArgumentParser(prog="expenses")
    parser.add_argument("--file", default=os.environ.get("EXPENSES_FILE", "expenses.jsonl"))
    parser.add_argument("-v", "--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="note an expense")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("--note", default="")
    add.add_argument("--date", default=date.today().isoformat())

    report = commands.add_parser("report", help="show a month by category")
    report.add_argument("--month", default=date.today().isoformat()[:7])
    return parser


def run(args):
    if args.command == "add":
        day = date.fromisoformat(args.date).isoformat()     # a ValueError for 2026-02-30
        cents = parse_amount(args.amount)
        add_expense(args.file, {"date": day, "cents": cents, "category": args.category, "note": args.note})
        print(f"added {format_amount(cents)} for {args.category}")
    else:
        date.fromisoformat(args.month + "-01")
        for line in month_report(load_expenses(args.file), args.month):
            print(line)


def main(argv=None):
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")
    try:
        run(args)
    except (ValueError, OSError) as e:
        print(f"expenses: {e}", file=sys.stderr)
        return 1
    return 0
```

```text
# expenses/__main__.py
import sys

from expenses.cli import main

sys.exit(main())
```

`python -m expenses` runs the file `__main__.py` of the package.

One thing is new: `os.environ.get("EXPENSES_FILE", ...)` reads an **environment variable**. With it, you can set the place of your file once for all commands. It's also the usual place for passwords and keys, because they mustn't stand in the code.

**The tests.** Most of them check the parts that calculate, and a few check the whole program:

```text
# tests/test_money.py
import pytest

from expenses.money import format_amount, parse_amount


@pytest.mark.parametrize("text, cents", [("12.50", 1250), ("3", 300), ("0.05", 5)])
def test_parse_amount(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize("text", ["", "12.5", "-3", "1,50", ".50", "0", "1e3", "12.345", "²"])
def test_parse_amount_refuses(text):
    with pytest.raises(ValueError):
        parse_amount(text)


def test_format_amount():
    assert [format_amount(c) for c in (1250, 300, 5)] == ["12.50", "3.00", "0.05"]
```

```text
# tests/test_storage.py
from expenses.storage import add_expense, load_expenses

TEA = {"date": "2026-03-01", "cents": 300, "category": "food", "note": "thé"}


def test_what_was_added_comes_back(tmp_path):
    path = tmp_path / "e.jsonl"
    assert load_expenses(path) == []
    add_expense(path, TEA)
    add_expense(path, TEA)
    assert load_expenses(path) == [TEA, TEA]


def test_a_damaged_line_is_skipped_and_reported(tmp_path, caplog):
    path = tmp_path / "e.jsonl"
    path.write_text('{"date": "2026-0\n[]\n', encoding="utf-8")
    add_expense(path, TEA)
    assert load_expenses(path) == [TEA]
    assert "e.jsonl:1 is damaged" in caplog.text
    assert "e.jsonl:2 is damaged" in caplog.text
```

```text
# tests/test_report.py
from expenses.report import month_report


def expense(date, cents, category):
    return {"date": date, "cents": cents, "category": category, "note": ""}


def test_the_largest_category_comes_first():
    expenses = [
        expense("2026-03-01", 300, "food"),
        expense("2026-03-31", 120000, "rent"),
        expense("2026-03-09", 250, "food"),
        expense("2026-04-01", 999, "food"),
    ]
    assert month_report(expenses, "2026-03") == [
        "rent   1200.00",
        "food      5.50",
        "total  1205.50",
    ]


def test_an_empty_month():
    assert month_report([], "2026-03") == ["No expenses in 2026-03"]
```

```text
# tests/test_cli.py
import pytest

from expenses.cli import main


@pytest.fixture
def run(tmp_path, capsys):
    """Call the program with a file of its own. Returns exit code, stdout and stderr."""

    def call(*words):
        code = main(["--file", str(tmp_path / "e.jsonl"), *words])
        out, err = capsys.readouterr()
        return code, out, err

    return call


def test_add_and_report(run):
    assert run("add", "3.00", "food", "--date", "2026-03-01") == (0, "added 3.00 for food\n", "")
    assert run("report", "--month", "2026-03") == (0, "food   3.00\ntotal  3.00\n", "")


@pytest.mark.parametrize("words", [
    ("add", "3,00", "food"),
    ("add", "3.00", "food", "--date", "2026-02-30"),
    ("report", "--month", "march"),
])
def test_mistakes_are_explained_on_stderr(run, words):
    code, out, err = run(*words)
    assert (code, out) == (1, "")
    assert err.startswith("expenses: ")


def test_a_missing_command_is_refused(run):
    with pytest.raises(SystemExit) as stop:
        run()
    assert stop.value.code == 2
```

Run them, and then use the program:

```sh
python -m pytest
python -m expenses add 12.50 food --note lunch
python -m expenses report
python -m expenses report --month march
```

pytest should say `22 passed`. If it says `No module named 'expenses'`, you're in the wrong folder. The last command shows your error message. Now record it:

```sh
git add .
git status
git commit -m "Add an expense tracker"
```

`git status` before the commit shows what will be recorded. Your own expenses and `.venv` mustn't be in the list, thanks to `.gitignore`.

The module `money.py` has two small functions, and every other part of the program relies on them. This is why it's worth testing them so closely:

```python
def format_amount(cents):
    return f"{cents // 100}.{cents % 100:02}"


print([format_amount(c) for c in (1250, 300, 5)])
```

The program prints `['12.50', '3.00', '0.05']`.

**Make it yours.** Choose one, and work the way professionals do: a new branch, a failing test first, then the code, then a commit.

| Idea | What you practice |
|---|---|
| `expenses list --category food` | another subcommand that uses the same storage |
| `expenses undo` removes the last line | changing a file safely |
| a budget per category, with a warning in the report | reading settings |
| `report --csv` for a spreadsheet | a second format from the same data |
| read the bank's CSV export | validating data from outside |

> [!TIP]
> Show your project to somebody and let them use it without your help. Watch what they type. Each time they hesitate, you've found something to improve.

This was the last chapter of the Core part. You can now write, test and maintain a small program on your own. The Professional part goes on with larger amounts of data, databases, concurrency and speed.

# 11 · Data structures and algorithms
Professional: Choose a structure by the operation you repeat, and see how each algorithm follows from it.

## Pick the structure by its cheap operation
id: py_structures
minutes: 9
summary: Every container makes some operations cheap and others expensive. Write down what you repeat, then choose.
concepts: complexity, deque, heapq, OrderedDict, choosing structures

> [!NOTE]
> After this chapter you can:
> - choose a container by the operation you repeat (lab *Build an LRU cache*)
> - follow connections between things (labs *Find the way through a warehouse*, *Find the cheapest route* and *Challenge: Which accounts belong together?*)
> - reuse results of smaller problems (lab *Suggest the command they meant*)
> - repair a binary search that never ends (lab *Repair: The search that never ends*)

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

## Find the way through a warehouse
id: warehouse_steps
difficulty: easy
minutes: 18
concepts: BFS, grids, queue

A robot in a warehouse starts at `S` and has to reach `G`. It can move up, down, left or right, one square per step. It can't enter a square with a shelf (`#`), and it can't leave the plan.

`solve(plan)` gets the plan as a list of texts, all of the same length. Return the smallest number of steps from `S` to `G`, or `None` if there is no way.

```text
S.#G
..#.        7 steps, around the shelves
....
```

This plan is `["S.#G", "..#.", "...."]`, and the result is `7`.

A plan can have 200 rows and 200 columns.

### Hints
- Nobody gives you a graph here. What are the nodes, and which up to four neighbors does a square have?
- A square is known by its row and its column. What can you use as a key in the dict of the distances?
- What happens in Python if a robot in row 0 goes up, and you read `plan[-1]`? Which check do you need before you look at the square?
- The rest is `distances` from the lesson. When can you stop?

### Starter
```python
def solve(plan):
    return None
```

### Solution
```python
from collections import deque


def solve(plan):
    for r, row in enumerate(plan):
        if "S" in row:
            start = r, row.index("S")
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if plan[r][c] == "G":
            return dist[r, c]
        for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]:
            if not (0 <= nr < len(plan) and 0 <= nc < len(plan[0])):
                continue                        # outside of the plan
            if plan[nr][nc] == "#" or (nr, nc) in dist:
                continue                        # a shelf, or reached before
            dist[nr, nc] = dist[r, c] + 1
            queue.append((nr, nc))
    return None
```

### Files
```python file=problem.py
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=8):
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is a square handled more than once?")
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


def reference(plan):
    squares = {(r, c): x for r, row in enumerate(plan) for c, x in enumerate(row) if x != "#"}
    ring = {p for p, x in squares.items() if x == "S"}
    seen, steps = set(ring), 0
    while ring:
        if any(squares[p] == "G" for p in ring):
            return steps
        ring = {q for r, c in ring for q in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if q in squares} - seen
        seen |= ring
        steps += 1
    return None


def call(module, args):
    (plan,) = args
    return _limited(lambda: module.solve(list(plan)))


def cases():
    n = 200
    empty = ["S" + "." * (n - 1)] + ["." * n] * (n - 2) + ["." * (n - 1) + "G"]
    snake = []
    for r in range(n - 1):
        snake.append("." * n if r % 2 == 0 else "#" * (n - 1) + "." if r % 4 == 1 else "." + "#" * (n - 1))
    snake[0] = "S" + snake[0][1:]
    snake[-1] = snake[-1][:-1] + "G"
    rows = [
        (["S.#G", "..#.", "...."], "around the shelves"),
        (["SG"], "next to each other"),
        (["S.G"], "one row"),
        (["S", ".", "G"], "one column"),
        (["S#G"], "no way"),
        (["S..", "###", "..G"], "a wall across the plan"),
        (["S#.", "##.", "..G"], "locked in"),
        (["S...", "###.", "G..."], "only one gap"),
        (["#G#", "...", ".S."], "goal in the first row"),
        (["S.", "#.", "G#"], "corners don't count as neighbors"),
        ([".#G", ".#.", "S#."], "the edges aren't connected"),
        (empty, "200 x 200, empty"),
        (snake, "200 x 199, one long way"),
    ]
    return [{"plan": p, "_name": name} for p, name in rows]


def build():
    return Problem(slug="warehouse_steps", title="Find the way through a warehouse", difficulty="easy",
                   summary="BFS, grids, queue", params=["plan"], reference=reference, functional_cases=cases, call=call)
```

### Editorial
Each free square is a node, and its neighbors are calculated instead of looked up:

```python
from collections import deque


def solve(plan):
    for r, row in enumerate(plan):
        if "S" in row:
            start = r, row.index("S")
    dist = {start: 0}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if plan[r][c] == "G":
            return dist[r, c]
        for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]:
            if not (0 <= nr < len(plan) and 0 <= nc < len(plan[0])):
                continue                        # outside of the plan
            if plan[nr][nc] == "#" or (nr, nc) in dist:
                continue                        # a shelf, or reached before
            dist[nr, nc] = dist[r, c] + 1
            queue.append((nr, nc))
    return None
```

The rest is the search from the lesson. It explores the plan in rings, so the first time it takes `G` out of the queue, the distance is the smallest.

The range check comes **before** `plan[nr][nc]`. Without it, going up from row 0 reads `plan[-1]`, the last row, and the robot walks through the wall of the building. No error tells you.

Note the square in `dist` when you put it **into** the queue. If you wait until it comes out, up to four neighbors add it first, each copy adds its own neighbors, and on an empty plan the queue explodes.

Maps in games, floods in a landscape and the "fill" tool of a painting program are the same problem.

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
- Take `[1, 3, 2]` as a window. Can the 1 ever become the maximum again? Which values may you forget as soon as a larger one arrives?
- If you always forget those, how are the remaining values ordered? Where is the maximum then?
- Values also have to leave because they get too old. How do you notice that, if you store positions instead of values?
- You remove at both ends. Which container does that cheaply?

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
- One question needs one pass over the list. What can you prepare once, so that no question needs a pass?
- In a sorted list, all events of a range are next to each other. Which two positions do you need?
- The range includes `lo` and excludes `hi`. Which of the two `bisect` functions fits for each end? Try `[5, 5, 9]` with the range from 5 to 9.
- What does your subtraction give for a range with `hi < lo`?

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
- What counts as a use? Make a list of all methods and cases that change the order.
- `RecentFiles` from the lesson does nearly the same. What does a cache have to store in addition?
- In which case does `put` make the cache grow, and in which not? When do you have to check the capacity?
- `get` returns `None` for a key that is absent. Does your code also work if the stored value is 0?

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
- The lesson splits the values into a smaller and a larger half. Which of the halves has the lower median on top, and which one may hold one value more?
- A new value could belong to either half. How do you find out where, without searching?
- After the insertion, one half may be too large. Which single value has to move?
- `heapq` only gives you the smallest. What do you store in the half where you need the largest?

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
- The lesson's graph was a dict of dicts. What would happen there to two links between the same pair? What can you store instead?
- When is the cost of a router final: when you first see it, or when it comes out of the heap?
- A router can be in the heap several times. How do you recognize an entry that is out of date?
- When may you stop early? And what do you return if the heap becomes empty first?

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
- Look at the last characters of the two words. What are the cases, and which smaller question remains in each?
- Answer the three questions from the lesson in full sentences: what does a cell mean, how does it follow from smaller ones, what are the first row and column?
- How many changes turn `"abc"` into the empty text? That's one cell at the edge of the table.
- Fill in the table for `"at"` and `"cat"` on paper, before you write the loop.
- You need the best command, but only within `limit`. What do you do if there are no commands at all?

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

## Challenge: Which accounts belong together?
id: same_person
difficulty: medium
minutes: 25
concepts: challenge, choose the method

Many people have opened several accounts in a shop. `accounts` is a list, and each entry is the list of the e-mail addresses of one account. Two accounts belong to the same person if they have **an address in common**. This also works through others: if account 0 shares an address with 1, and 1 shares another one with 2, all three belong to the same person.

Return the groups of accounts as lists of positions. Each list is sorted, and the groups are ordered by their first position. An account without a partner is a group of its own.

```text
accounts = [["ann@x", "a@work"], ["bob@x"], ["a@work", "ann@home"], ["cy@x"], ["ann@home"]]
result   = [[0, 2, 4], [1], [3]]
```

There can be 100 000 accounts, and all of them can belong to one long chain.

### Hints
- Draw the five accounts of the example as points. When do you draw a line between two points? What does a group look like in that picture?
- If you stand on account 0, how do you find its neighbors without looking at all other accounts? Prepare something once that answers this quickly.
- You know a way to visit everything that can be reached from one point. What do you do when nothing more can be reached, and points are left?
- 50 000 accounts share the same address. How often do you go through that long list?

### Starter
```python
def solve(accounts):
    pass
```

### Solution
```python
from collections import deque


def solve(accounts):
    accounts_with = {}                          # address -> positions of the accounts that have it
    for i, addresses in enumerate(accounts):
        for address in addresses:
            accounts_with.setdefault(address, []).append(i)

    groups = []
    seen = [False] * len(accounts)
    for start in range(len(accounts)):
        if seen[start]:
            continue
        seen[start] = True
        group = []
        waiting = deque([start])
        while waiting:
            i = waiting.popleft()
            group.append(i)
            for address in accounts[i]:
                for other in accounts_with.pop(address, []):    # each address is followed only once
                    if not seen[other]:
                        seen[other] = True
                        waiting.append(other)
        groups.append(sorted(group))
    return groups
```

### Files
```python file=problem.py
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=5):
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is a long list searched again and again?")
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


def reference(accounts):
    parent = list(range(len(accounts)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner = {}
    for i, addresses in enumerate(accounts):
        for a in addresses:
            x, y = root(i), root(owner.setdefault(a, i))
            parent[max(x, y)] = min(x, y)
    groups = {}
    for i in range(len(accounts)):
        groups.setdefault(root(i), []).append(i)
    return [groups[r] for r in sorted(groups)]


def big(seed, n=100_000):
    chain = [[f"c{i}", f"c{i + 1}"] for i in range(n // 2)]
    shared = [["everyone", f"own{i}"] for i in range(n // 2)]
    return {"accounts": chain + shared}


def call(module, args):
    return _limited(lambda: module.solve(*args))


def cases():
    rng = random.Random(4)
    rows = [
        [["ann@x", "a@work"], ["bob@x"], ["a@work", "ann@home"], ["cy@x"], ["ann@home"]],
        [],
        [[]],
        [[], []],
        [["a"], ["b"], ["a", "b"]],
        [["a"], ["b"], ["c"], ["c", "b"], ["b", "a"]],
        [["a", "a"], ["A"]],
        [["d", "e"], ["a", "b"], ["b", "c"], ["c", "d"], ["f"]],
    ]
    rows += [[[f"m{rng.randrange(14)}" for _ in range(rng.randrange(1, 3))] for _ in range(9)] for _ in range(5)]
    return [{"accounts": r} for r in rows] + [{**big(1), "_name": "100k accounts"}]


def build():
    return Problem(slug="same_person", title="Challenge: Which accounts belong together?", difficulty="medium",
                   summary="challenge, choose the method", params=["accounts"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 1500})
```

### Editorial
The accounts are the points of a **graph**, and a common address connects two points. A group is everything that can be reached from one point. So you start at each account that hasn't been visited, and do the breadth-first search you know from the shortest route.

You don't have to store the lines between accounts. The dict from address to accounts answers "who are my neighbors?".

`pop` instead of `[]` matters for speed. If 50 000 accounts share an address, each of them would go through the same list of 50 000. After the first visit, the list has done its job.

A recursive function also visits everything, but a chain of 50 000 accounts is far deeper than the about 1000 nested calls that Python allows.

```python
from collections import deque


def solve(accounts):
    accounts_with = {}                          # address -> positions of the accounts that have it
    for i, addresses in enumerate(accounts):
        for address in addresses:
            accounts_with.setdefault(address, []).append(i)

    groups = []
    seen = [False] * len(accounts)
    for start in range(len(accounts)):
        if seen[start]:
            continue
        seen[start] = True
        group = []
        waiting = deque([start])
        while waiting:
            i = waiting.popleft()
            group.append(i)
            for address in accounts[i]:
                for other in accounts_with.pop(address, []):    # each address is followed only once
                    if not seen[other]:
                        seen[other] = True
                        waiting.append(other)
        groups.append(sorted(group))
    return groups
```

## Repair: The search that never ends
id: repair_search
difficulty: medium
minutes: 20
concepts: existing code, debugging, binary search

The log viewer of your team jumps to a point in time. `solve(times, wanted)` gets a **sorted** list of numbers. It returns the position of the first one that is `wanted` or larger. If all are smaller, it returns `len(times)`.

Two reports came in:

- "Sometimes the viewer hangs forever."
- "If several lines have the same time, it doesn't always jump to the first one."

Repair it. It must stay a binary search: the tests count how often you look into the list, and 30 looks have to be enough for a million entries.

You can reproduce the first report with `solve([10, 20], 15)`. Before you change anything, write down `low`, `high` and `middle` for each round.

### Hints
- What are `low` and `high` in the round that repeats forever? What would have to change in each round, so that the loop must end?
- Decide what `low` and `high` mean, in one sentence each. For example: "everything before `low` is smaller than `wanted`". Then check each line against it.
- If `times[middle] == wanted`, do you already know that it's the first one?
- Which positions can be the answer for a list with 3 entries? Can your `high` reach all of them?

### Starter
```python
def solve(times, wanted):
    low = 0
    high = len(times) - 1
    while low < high:
        middle = (low + high) // 2
        if times[middle] == wanted:
            return middle
        if times[middle] < wanted:
            low = middle
        else:
            high = middle
    return low
```

### Solution
```python
def solve(times, wanted):
    low = 0                                     # everything before low is smaller than wanted
    high = len(times)                           # everything from high on is wanted or larger
    while low < high:
        middle = (low + high) // 2
        if times[middle] < wanted:
            low = middle + 1
        else:
            high = middle
    return low
```

### Files
```python file=problem.py
from gymkit.spec import Problem


class TooManyLooks(Exception):
    pass


class Counted:
    """A list that counts how often someone looks into it."""

    def __init__(self, data):
        self.data, self.looks = data, 0

    def __len__(self):
        return len(self.data)

    def __getitem__(self, i):
        self.looks += len(self.data[i]) if isinstance(i, slice) else 1
        if self.looks > 30:
            raise TooManyLooks
        return self.data[i]


def reference(times, wanted):
    if isinstance(times, int):
        times = range(0, 2 * times, 2)
    return sum(1 for t in times if t < wanted)


def call(module, args):
    times, wanted = args
    if isinstance(times, int):
        times = range(0, 2 * times, 2)
    try:
        return module.solve(Counted(times), wanted)
    except TooManyLooks:
        return "looked more than 30 times"


def cases():
    out = [{"times": [10, 20], "wanted": w} for w in (5, 10, 15, 20, 25)]
    out += [{"times": [], "wanted": 1}, {"times": [3], "wanted": 3}, {"times": [3], "wanted": 4}]
    out += [{"times": [1, 5, 5, 5, 5, 5, 9], "wanted": w} for w in (1, 5, 6, 9, 10)]
    out += [{"times": [7] * 20, "wanted": 7}, {"times": [1, 2, 3], "wanted": 3}]
    out += [{"times": 1_000_000, "wanted": w, "_name": f"a million entries, wanted {w}"} for w in (-1, 777_777, 1_999_998, 5_000_000)]
    return out


def build():
    return Problem(slug="repair_search", title="Repair: The search that never ends", difficulty="medium",
                   summary="existing code, debugging, binary search", params=["times", "wanted"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
For `solve([10, 20], 15)`, the first round has `low = 0`, `high = 1` and `middle = 0`. `times[0]` is smaller, so `low` becomes `middle`, which is 0 again. Nothing has changed, and nothing ever will.

| Line | Problem | Repair |
|---|---|---|
| `low = middle` | the range doesn't shrink | `middle + 1`: this entry is too small, so it can't be the answer |
| `return middle` | an equal entry may come earlier | keep searching on the left |
| `high = len(times) - 1` | the answer `len(times)` is out of reach | start with `len(times)` |

The two comments in the solution say what is true in **every** round. Such a sentence is called an **invariant**. With it, you can check each line on its own, and at the end `low == high` gives the answer.

In your own programs, use `bisect_left(times, wanted)`. It does exactly this.

```python
def solve(times, wanted):
    low = 0                                     # everything before low is smaller than wanted
    high = len(times)                           # everything from high on is wanted or larger
    while low < high:
        middle = (low + high) // 2
        if times[middle] < wanted:
            low = middle + 1
        else:
            high = middle
    return low
```

# 12 · Text and data formats
Professional: Strings, regular expressions, CSV, JSON and dates. Parse strictly and decide what a bad record does.

## From text to data and back
id: py_parsing
minutes: 9
summary: Files and networks carry text. Read it with the module for its format, and convert it at the edge of your program.
concepts: json, csv, parsing, serialization, encoding

> [!NOTE]
> After this chapter you can:
> - read JSON and CSV, and report bad rows clearly (labs *Clean the replica requests* and *Split a CSV record strictly*)
> - walk through nested data with recursion (lab *Flatten a JSON config*)
> - calculate with times in different zones (lab *Count events in a UTC window*)
> - find patterns in text, and put text safely into a web page (labs *Check product codes*, *Summarize an access log* and *Challenge: Fill in a template*)

Inside your program there are numbers, lists and dates. A file or a network connection carries only text. Turning text into values is called **parsing**, and the way back is called serializing. For the common formats, the standard library does both.

**JSON** describes nested data. You stored your expenses in it in chapter 10. Its objects, arrays, strings and numbers become dicts, lists, strings and numbers:

```pycon
>>> import json
>>> config = json.loads('{"name": "api", "ports": [80, 443], "debug": false}')
>>> config["ports"][1]
443
>>> json.dumps({"ok": True, "user": None})
'{"ok": true, "user": null}'
```

| JSON | Python | Watch out |
|---|---|---|
| `{"a": 1}` | `dict` | keys are always strings: `{1: "x"}` comes back as `{"1": "x"}` |
| `[1, 2]` | `list` | a tuple comes back as a list |
| `"text"` | `str` | JSON allows only double quotes |
| `7`, `7.5` | `int`, `float` | |
| `true`, `false` | `True`, `False` | |
| `null` | `None` | |

There is no JSON form for dates, sets or your own classes. `json.dumps` raises a `TypeError` for them, so turn them into text or lists first.

The names are easy to mix up: `loads` and `dumps` work with a **s**tring, `load(file)` and `dump(data, file)` with an open file.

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
- Which of the three kinds of check comes first: structure, conversion or limits? Why can't you change the order?
- What does `split` give for a line with no comma, and for one with two?
- Which single line can raise an exception? Put only that one into `try`.
- After a bad line, the next one should still be handled. Which word ends only the current pass?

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

You know the answer from chapter 4: none. You write a function that handles **one** level and calls **itself** for everything inside. That's recursion, and it works because each part of the data is again data of the same kind, only smaller.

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
- Which cases can a value be? Which of them have something inside, and which are the end of a path?
- Write the function for one level, and let it call itself for what's inside. Which second argument tells it where it is?
- An empty dict is a leaf here. In which case does your code handle it?
- What does your path look like on the first level? Where does a leading dot come from, and how do you avoid it?
- What does `json.loads` raise for broken text? The first lesson of this chapter shows it.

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

In chapter 9 you calculated with days. Now the clock comes in, and it brings a new problem.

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

| You have | You want | Write |
|---|---|---|
| nothing | the current moment | `datetime.now(timezone.utc)` |
| ISO text | a datetime | `datetime.fromisoformat(text)` |
| other text | a datetime | `datetime.strptime("08.03.2026", "%d.%m.%Y")` (this one is naive) |
| seconds since 1970 | a datetime | `datetime.fromtimestamp(seconds, timezone.utc)` |
| a datetime | ISO text | `t.isoformat()` |
| a datetime | text in your own format | `t.strftime("%d.%m. %H:%M")` |
| an aware datetime | the same moment on another clock | `t.astimezone(timezone.utc)` |
| two datetimes | the time between them | `later - earlier`, a `timedelta` |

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
- Which three things can happen to an event: inside, outside, rejected?
- How does the lesson tell an aware time from a naive one?
- Do you have to convert anything before you compare two aware times? Try the two texts from the task.
- `[start, end)`: which end belongs to the window?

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
- Start with the scanner from the lesson. Which rules change, if a comma separates instead of a space?
- At the start of a field, one character tells you which kind it is. Which three possibilities are there?
- You are inside quotes and find a `"`. What does the character after it tell you?
- After a field you are at a comma or at the end. What does a comma at the very end of the line mean?
- Go through `a"b`, `"a`, `"a"b` and an empty line by hand.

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
minutes: 10
summary: Describe a text pattern in a small language, and check or search a text with it.
concepts: re, character classes, groups, fullmatch, raw strings

You could write a scanner for lines such as `allow db.local:5432`. For flat patterns there's a shorter way: describe what the text looks like, and let the `re` module search for it. The description is a **regular expression**.

Most characters stand for themselves. A few have a special meaning, and nearly everything is built from these:

| Write | Means |
|---|---|
| `\d` `\w` `\s` | a digit, a word character (letter, digit, `_`), a whitespace character |
| `[abc]` `[a-z]` `[^"]` | one of these, one from this range, anything except this |
| `x*` `x+` `x?` | any number of `x`, at least one, at most one |
| `x{3}` `x{2,3}` | exactly three `x`, two or three |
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

The module has a function for each question:

| You want | Write | You get |
|---|---|---|
| the first match, anywhere | `re.search(p, text)` | a match or `None` |
| to know whether the **whole** text fits | `re.fullmatch(p, text)` | a match or `None` |
| all matches as texts | `re.findall(p, text)` | a list |
| all matches with their groups | `re.finditer(p, text)` | an iterator of matches |
| to replace every match | `re.sub(p, new, text)` | a new text |

If you use a pattern often, `re.compile(p)` gives you an object with the same functions as methods, such as `rule.fullmatch(text)`.

The `r` before the string makes it **raw**: Python then leaves backslashes alone. Always write patterns that way.

The program below reads table names from a restaurant. A rule such as "a letter, a dash, then a number of one or two digits, and perhaps `window` behind it" becomes one line:

```python
import re

TABLE = re.compile(r"([A-F])-([0-9]{1,2})(?: (window|garden))?")


def read_table(text):
    m = TABLE.fullmatch(text)
    if m is None:
        return None                             # always check this first
    return m[1], int(m[2]), m[3]


assert read_table("B-7") == ("B", 7, None)      # a group that took no part is None
assert read_table("Z-7") is None
assert read_table("B-7 window please") is None  # fullmatch: all of it has to fit
assert TABLE.match("B-7 window please")         # match: only the beginning has to fit
print(read_table("C-12 garden"))
```

The program prints `('C', 12, 'garden')`.

Read the pattern from left to right:

| Piece | Means |
|---|---|
| `([A-F])` | group 1: one letter from `A` to `F` |
| `-` | a dash |
| `([0-9]{1,2})` | group 2: one or two digits |
| `(?: ... )?` | everything in here together, or nothing; `(?:` groups without remembering |
| `(window\|garden)` | group 3: one of these words |

Two mistakes are common when a pattern should **validate** a text:

- **Using `search` or `match`.** They are content if a part fits. Use `fullmatch`.
- **Using `\d` for digits.** It also matches the digits of other scripts, such as `٤`. Write `[0-9]`, or pass `re.ASCII`.

## Check product codes
id: product_codes
difficulty: easy
minutes: 15
concepts: regular expressions, groups, fullmatch

A shop's product codes look like `TS-0042/XL`:

| Part | Rule |
|---|---|
| kind | 2 or 3 letters from `A` to `Z` |
| `-` | |
| number | exactly 4 digits from `0` to `9` |
| size | may be missing; otherwise `/` and one of `S`, `M`, `L`, `XL` |

`solve(code)` returns `[kind, number, size]` with the number as an `int`. If the size is missing, it's `None`. If anything about the text doesn't fit, return `None`.

`solve("TS-0042/XL")` gives `["TS", 42, "XL"]`, and `solve("CAP-1000")` gives `["CAP", 1000, None]`.

### Hints
- Write a pattern for each row of the table, and test it alone with `re.fullmatch`.
- How do you say "2 or 3 times", and how "exactly 4 times"? The first table in the lesson has a row for both.
- The `/` is allowed only together with a size. Which parts belong into one group that may be missing as a whole?
- What do you get for a group that took no part in the match?

### Starter
```python
import re


def solve(code):
    m = re.match(r"(\w+)-(\d+)", code)
    return [m[1], int(m[2]), None]
```

### Solution
```python
import re

CODE = re.compile(r"([A-Z]{2,3})-([0-9]{4})(?:/(S|M|L|XL))?")


def solve(code):
    m = CODE.fullmatch(code)
    if m is None:
        return None
    return [m[1], int(m[2]), m[3]]
```

### Files
```python file=problem.py
from gymkit.spec import Problem

UPPER = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
DIGITS = set("0123456789")


def solve(code):
    front, slash, size = code.partition("/")
    kind, dash, number = front.partition("-")
    if not dash or not 2 <= len(kind) <= 3 or not set(kind) <= UPPER:
        return None
    if len(number) != 4 or not set(number) <= DIGITS:
        return None
    if slash and size not in ("S", "M", "L", "XL"):
        return None
    return [kind, int(number), size if slash else None]


def cases():
    rows = [
        ("TS-0042/XL", "with a size"),
        ("CAP-1000", "without a size"),
        ("TS-0000/S", "number 0"),
        ("TS-0042/M", "size M"),
        ("TS-0042/L", "size L"),
        ("T-0042", "one letter"),
        ("TSHI-0042", "four letters"),
        ("ts-0042", "small letters"),
        ("TS-042", "three digits"),
        ("TS-00421", "five digits"),
        ("TS-0042/", "a slash without a size"),
        ("TS-0042XL", "a size without a slash"),
        ("TS-0042/XXL", "a size that doesn't exist"),
        ("TS-0042/XL, sold out", "text behind it"),
        ("my TS-0042", "text in front of it"),
        ("TS-0042\n", "a line break at the end"),
        ("ÄÖ-0042", "letters outside A to Z"),
        ("TS-٠٠٤٢", "digits of another script"),
        ("TS0042", "no dash"),
        ("", "empty text"),
    ]
    return [{"code": c, "_name": n} for c, n in rows]


def build():
    return Problem(slug="product_codes", title="Check product codes", difficulty="easy",
                   summary="regular expressions, groups, fullmatch", params=["code"], reference=solve,
                   functional_cases=cases)
```

### Editorial
Each part of the pattern is one row of the table:

| Pattern | Part |
|---|---|
| `([A-Z]{2,3})` | the kind |
| `-` | the dash |
| `([0-9]{4})` | the number |
| `(?:/(S\|M\|L\|XL))?` | slash and size together, or neither |

```python
import re

CODE = re.compile(r"([A-Z]{2,3})-([0-9]{4})(?:/(S|M|L|XL))?")


def solve(code):
    m = CODE.fullmatch(code)
    if m is None:
        return None
    return [m[1], int(m[2]), m[3]]
```

`fullmatch` returns `None` if anything is left over, so `TS-0042/XXL` and `TS-0042\n` are refused. With `match`, both would be accepted.

`[0-9]` is clearer than `\d` here, because `\d` also accepts digits of other scripts. And `int` would convert them without complaint.

A group that took no part gives `None`, which is just what the task wants for a missing size.

## Longer patterns
id: py_regex_long
minutes: 10
summary: Give the parts names, spread a pattern over several lines, and keep it from taking too much.
concepts: re, named groups, VERBOSE, greedy matching, escapes

A pattern for a whole line of a log gets long, and soon nobody can read it, not even its author. `m[4]` doesn't say what it is either. So for a longer pattern, give the groups names and spread it over several lines. With `re.VERBOSE`, spaces and comments in the pattern are ignored:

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
assert RULE.fullmatch("deny web; rm -rf /") is None

line = 'a="1" b="2"'
assert re.findall(r'"(.*)"', line) == ['1" b="2']     # takes as much as possible
assert re.findall(r'"([^"]*)"', line) == ["1", "2"]   # stops at the next quote

quoted = re.compile(r'"((?:[^"\\]|\\.)*)"')     # not a quote or backslash, or an escaped character
print(quoted.search(r'say "a \"b\" c" now')[1])
```

The program prints `a \"b\" c`.

`(?P<port> ... )` is a group with the name `port`, and `m["port"]` reads it.

**`*` and `+` are greedy.** They take as much as they can. That's why `"(.*)"` found one long text, from the first quote to the last one. Say what must not be inside, `[^"]*`, instead of `.*`.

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
- Write down one line and mark its parts. Then write a pattern for each part alone, and test it.
- The request is in quotes, but it may contain `\"`. The last pattern in the lesson handles just that.
- Which function makes sure that the **whole** line fits, and not only its beginning?
- The size can be a number or `-`. Is it easier to decide that in the pattern or afterwards?
- Take the request apart after the match. How many parts must it have, and what do you cut off to get the path?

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

## Challenge: Fill in a template
id: render_template
difficulty: medium
minutes: 25
concepts: challenge, choose the method, security

A web page consists of a fixed text with gaps:

```text
<p>Hello {{ name }}, you have {{count}} messages.</p>
```

Write `solve(template, values)`, which fills the gaps from a dict:

- A gap is `{{`, a name, and `}}`. There may be spaces around the name. A name has letters `a` to `z` in either case, digits and `_`, and doesn't begin with a digit.
- The value is put in as text. Numbers become text the usual way.
- **Users can type their own names.** Someone might call themselves `<script>...`, and then a stranger's program would run in the browser of every visitor. So replace these characters in each value: `&` by `&amp;`, `<` by `&lt;`, `>` by `&gt;`, `"` by `&quot;` and `'` by `&#x27;`. The template itself stays as it is.
- `{{ name | raw }}` puts in the value **without** these replacements, for text you trust.
- A value that contains `{{ other }}` is only text. It isn't filled in again.
- If a name isn't in `values`, raise a `KeyError` with that name.
- Anything else with braces, such as `{{ }}`, `{ name }` or `{{ 2x }}`, stays as it is.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `pattern.sub(function, text)` | calls `function(match)` for each match, and puts its result there |
| `match.group(1)` | the text of the first group, or `None` if that group was left out |
| `html.escape(text)` | replaces `&`, `<`, `>`, `"` and `'` as described above |

### Hints
- Which tool finds all pieces of a text with a certain form, and lets you decide for each what comes in its place?
- Write down one gap, and mark the parts: braces, spaces, name, the optional ` | raw`. Build your pattern part by part.
- What happens with `values = {"a": "{{ b }}", "b": "x"}` if you use `replace` in a loop?
- If you replace `<` first and `&` afterwards, what becomes of `<`?

### Starter
```python
def solve(template, values):
    pass
```

### Solution
```python
import html
import re

GAP = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*(\|\s*raw\s*)?\}\}")


def solve(template, values):
    def fill(match):
        name, raw = match.groups()
        text = str(values[name])
        return text if raw else html.escape(text)

    return GAP.sub(fill, template)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

NAMED = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"}
LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"


def is_name(s):
    return s != "" and s[0] in LETTERS and all(c in LETTERS + "0123456789" for c in s)


def reference(template, values):
    out, i = [], 0
    while i < len(template):
        end = template.find("}}", i)
        if template.startswith("{{", i) and end >= 0:
            name, bar, option = template[i + 2:end].partition("|")
            if is_name(name.strip()) and (not bar or option.strip() == "raw"):
                if name.strip() not in values:
                    return f"KeyError {name.strip()}"
                text = str(values[name.strip()])
                out.append(text if bar else "".join(NAMED.get(c, c) for c in text))
                i = end + 2
                continue
        out.append(template[i])
        i += 1
    return "".join(out)


def call(module, args):
    try:
        return module.solve(*args)
    except KeyError as e:
        return f"KeyError {e.args[0]}"


def cases():
    rows = [
        ("<p>Hello {{ name }}, you have {{count}} messages.</p>", {"name": "Ann", "count": 3}, "statement"),
        ("{{ name }}", {"name": "<script>alert('x & \"y\"')</script>"}, "a dangerous name"),
        ("{{ a | raw }}{{ a|raw }}{{a}}", {"a": "<b>"}, "raw"),
        ("{{ a }} {{ b }}", {"a": "{{ b }}", "b": "x"}, "a value that looks like a gap"),
        ("{{ a }}", {"a": "&lt;"}, "already replaced once"),
        ("{{ a }}", {"a": "\\1 \\n \\g<0>"}, "backslashes in a value"),
        ("{{ }} { a } {{ 2x }} {{ a b }} {{a}} }} {{", {"a": 1}, "not gaps"),
        ("{{ nope }}", {"a": 1}, "missing name"),
        ("{{ nope | raw }}", {"a": 1}, "missing name with raw"),
        ("{{ a | upper }}", {"a": "x"}, "an unknown word after the bar"),
        ("{{ _a1 }}{{A}}", {"_a1": 0, "A": None}, "0 and None"),
        ("{{ a }}{{ a }}\n{{ a }}", {"a": "é"}, "several times"),
        ("{{{ a }}}", {"a": 1}, "three braces"),
        ("nothing", {}, "no gap"),
    ]
    return [{"template": t, "values": v, "_name": n} for t, v, n in rows]


def build():
    return Problem(slug="render_template", title="Challenge: Fill in a template", difficulty="medium",
                   summary="challenge, choose the method, security", params=["template", "values"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`re.sub` accepts a **function** in place of the replacement text. It's called once per gap, goes through the template once from left to right, and never looks at the text it has just put in. That solves the case of the value that looks like a gap.

If you pass a replacement **text** to `sub`, backslashes in it have a special meaning, and a user could type one.

Putting unchecked user text into a page is one of the most common security problems of web programs. It's called **cross-site scripting**, or XSS. Notice which way is the default here: the short form `{{ name }}` is the safe one, and the risky one needs an extra word. If it were the other way round, somebody would forget it one day.

In real projects, use a finished template library, such as Jinja, and check that this protection is on.

```python
import html
import re

GAP = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*(\|\s*raw\s*)?\}\}")


def solve(template, values):
    def fill(match):
        name, raw = match.groups()
        text = str(values[name])
        return text if raw else html.escape(text)

    return GAP.sub(fill, template)
```

# 13 · Files, bytes and binary formats
Professional: Replace files safely, read only the end of a big one, split a byte stream and recover a damaged log.

## Files, paths and safe replacement
id: py_files
minutes: 13
summary: Work with paths and folders, and replace a file so that nobody ever sees half of it.
concepts: pathlib, with, tempfile, os.replace, atomicity

> [!NOTE]
> After this chapter you can:
> - replace a file so that a crash leaves the old or the new one (lab *Replace a file safely*)
> - read only the part of a huge file that you need (lab *Show the last lines of a big file*)
> - read and write binary data (labs *Read the size of a picture*, *Split a byte stream into records* and *Recover a write-ahead log*)
> - accept files from strangers without opening a hole (lab *Review: Saving an upload*)

In chapter 6 you read and wrote text files. Now a closer look at paths, and at what can go wrong while you write. A `Path` knows its parts, and `/` puts paths together, on every operating system:

```pycon
>>> from pathlib import PurePosixPath as Path
>>> p = Path("logs") / "2026" / "app.log"
>>> p.name, p.suffix, p.stem, str(p.parent)
('app.log', '.log', 'app', 'logs/2026')
```

(`PurePosixPath` only makes this example print the same on Windows. In programs, use `from pathlib import Path`.)

| You want to | Write |
|---|---|
| ask whether it exists, is a file, is a folder | `p.exists()`, `p.is_file()`, `p.is_dir()` |
| read or write the whole file as text | `p.read_text(encoding="utf-8")`, `p.write_text(text, encoding="utf-8")` |
| the same with bytes | `p.read_bytes()`, `p.write_bytes(data)` |
| create a folder and those above it | `p.mkdir(parents=True, exist_ok=True)` |
| list a folder | `p.iterdir()` |
| find files by name, here or at any depth | `p.glob("*.log")`, `p.rglob("*.log")` |
| ask for the size in bytes | `p.stat().st_size` |
| delete a file | `p.unlink()` |
| change the ending | `p.with_suffix(".txt")` (only the path, not the file) |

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
- **Clean up.** If writing fails, delete the temporary file and let the exception continue.

For the draft you need a name that nobody else uses. `tempfile.mkstemp` creates such a file. It returns two things, the number under which the system has already opened it, and its path. `os.fdopen` turns the number into the file object you know:

```pycon
>>> import os, tempfile
>>> number, draft = tempfile.mkstemp(dir=".")
>>> with os.fdopen(number, "wb") as f:
...     f.write("né\n".encode("utf-8"))
4
>>> os.path.exists(draft)
True
>>> os.unlink(draft)
```

`write` returns how much it has written: bytes for a file in binary mode, characters for one in text mode. In text mode, Windows also writes `\n` as two bytes, `\r\n`, unless you open the file with `newline="\n"`. In binary mode, what you write is what you get.

Cleaning up has the same form every time. This is one of the few places for `except BaseException`. It also catches Ctrl+C (`KeyboardInterrupt`), which `except Exception` lets through. That's fine here, because the bare `raise` sends the same exception on:

```text
try:
    ...                       # write the draft, then os.replace(draft, path)
except BaseException:
    os.unlink(draft)          # whatever went wrong: no draft stays behind
    raise                     # and the caller hears about it
```

> [!NOTE]
> A closed file isn't always on the disk yet. The system may keep it in memory for some seconds, and a power cut in that time loses it. For data that must survive one, call `f.flush()` and `os.fsync(f.fileno())` before you close the draft. The first hands Python's buffer to the system, the second waits until the disk has it.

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
- What would a reader see while you write directly into `path`? Where can you write instead?
- Why must the temporary file be in the same folder? The lesson gives the reason. What is the folder of `"notes.txt"`?
- At which moment does the new content become visible? What must be finished before that?
- The next chunk can raise at any time. What has to be cleaned up then, and what happens to the exception?
- The number of bytes isn't the number of characters. At which point do you have the bytes in your hands?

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
- Where do you begin to read, if you want only the end? The lesson has a generator that goes through a file backwards.
- When have you read enough? Count the line breaks for `"a\nb\nc\n"` and `n = 2`. How many do you need to be sure where the first line starts? And without the last `\n`?
- A block can begin in the middle of a character. What has to happen before you decode?
- If a huge last line makes it slow, look at how you put the blocks together.
- What should happen for `n = 0`, and for an empty file?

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
minutes: 10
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

| | `str` | `bytes` | `bytearray` |
|---|---|---|---|
| Holds | characters | numbers from 0 to 255 | numbers from 0 to 255 |
| Written as | `"GET"` | `b"GET"` | `bytearray(b"GET")` |
| `x[0]` gives | `"G"` | `71` | `71` |
| Can be changed | no | no | yes |
| Becomes the other | `s.encode("utf-8")` | `b.decode("utf-8")` | `b.decode("utf-8")` |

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

Sometimes the bytes are simply not valid UTF-8, because they're damaged or in another encoding. You choose what happens then:

| Write | Effect on `b"n\xff"` |
|---|---|
| `data.decode("utf-8")` | a `UnicodeDecodeError`, which is a kind of `ValueError` |
| `data.decode("utf-8", errors="replace")` | `"n�"`: the character `�` stands for what couldn't be read |

`open` accepts `errors="replace"` too. Use it for text that only people read, such as a log. For data your program relies on, take the error.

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
- Which part of `words` from the lesson can you keep, and what changes with a separator of two bytes?
- The `\r` arrives at the end of one chunk, and the `\n` at the start of the next. Where must your search begin, to find them?
- A record of 8 MB arrives in 100 000 pieces. How often do you look at its first byte?
- One chunk holds 300 000 records. How often do you move the rest of the buffer?
- What may be left at the end, and when do you yield it?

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

## Numbers in binary files
id: py_struct
minutes: 8
summary: Store numbers in a fixed number of bytes, and read them from any position.
concepts: struct, byte order, binary formats

In a text file, the number 1920 takes four bytes and 7 takes one. So you can't jump to the hundredth number. You have to read all of them and look for the separators.

Pictures, sound and databases use **binary** formats. There, each number occupies a fixed number of bytes, and you know in advance where everything is. `struct` converts between numbers and bytes, following a format string:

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

As an example, take a small format for sound, a simplified form of WAV. Its description tells you what is where:

| Position | Bytes | Content |
|---|---|---|
| 0 | 4 | the letters `RIFF` |
| 4 | 2 | number of channels |
| 6 | 4 | samples per second |

```python
import struct


def read_sound(data):
    if len(data) < 10 or data[:4] != b"RIFF":   # too short, or something else
        return None
    channels, rate = struct.unpack_from("<HI", data, 4)   # from position 4: 2 bytes, then 4
    return channels, rate


data = b"RIFF" + struct.pack("<HI", 2, 44100) + b"the sound itself..."
assert struct.calcsize("<HI") == 6              # how many bytes the format takes
assert read_sound(data[:9]) is None
assert read_sound(b"RIFX" + data[4:]) is None
assert struct.unpack_from(">HI", data, 4) == (512, 1152122880)   # the wrong byte order
print(read_sound(data))
```

The program prints `(2, 44100)`.

`unpack_from(format, data, position)` reads in the middle of the data without cutting out a piece first. The rest behind it doesn't matter. `unpack` is stricter: the data must have exactly the right length.

If there are too few bytes, both raise a `struct.error`. It's not a `ValueError`, so check the length before you read.

Most formats begin with a few fixed bytes, such as `RIFF`. Compare them first. If they don't fit, the numbers behind them mean nothing.

## Read the size of a picture
id: png_size
difficulty: easy
minutes: 15
concepts: struct, bytes, binary formats

A web page needs the width and height of each picture. Loading and decoding a whole picture for that would be a waste, because in a PNG file they're in the first 24 bytes:

| Position | Bytes | Content |
|---|---|---|
| 0 | 8 | always `b"\x89PNG\r\n\x1a\n"` |
| 8 | 4 | length of the first block |
| 12 | 4 | always `b"IHDR"`, the name of the first block |
| 16 | 4 | width |
| 20 | 4 | height |

The numbers are unsigned and big-endian.

`solve(data)` gets the beginning of a file as `bytes` and returns `[width, height]`. If it isn't a PNG file, or if there are fewer than 24 bytes, return `None`.

### Hints
- Which slice of `data` contains the first 8 bytes? What can you compare it with?
- Which code of `struct` stands for an unsigned number in 4 bytes? The table in the lesson has it.
- `unpack_from(format, data, position)` can read two numbers in one call. What does the format look like, and where does it begin?
- What does `struct` do if the data is too short? Can you find that out before it happens?

### Starter
```python
import struct


def solve(data):
    return None
```

### Solution
```python
import struct


def solve(data):
    if len(data) < 24:
        return None
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack_from(">II", data, 16)
    return [width, height]
```

### Files
```python file=problem.py
from gymkit.spec import Problem

START = b"\x89PNG\r\n\x1a\n"


def png(width, height, rest=b""):
    return (START + (13).to_bytes(4, "big") + b"IHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big") + rest).hex()


def reference(data_hex):
    data = bytes.fromhex(data_hex)
    if len(data) < 24 or not data.startswith(START) or data[12:16] != b"IHDR":
        return None
    return [int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")]


def call(module, args):
    got = module.solve(bytes.fromhex(args[0]))
    return list(got) if isinstance(got, tuple) else got


def cases():
    rows = [
        (png(640, 480), "exactly 24 bytes"),
        (png(1920, 1080, bytes(range(200))), "more data behind it"),
        (png(1, 70000), "more than two bytes for a number"),
        (png(3_000_000_000, 1), "unsigned numbers"),
        (png(640, 480)[:-2], "one byte is missing"),
        (START.hex(), "only the first 8 bytes"),
        ("", "an empty file"),
        ((b"GIF89a" + bytes(30)).hex(), "a GIF file"),
        ((START.replace(b"\r\n", b"\n") + bytes.fromhex(png(2, 3))[8:] + b"x").hex(), "damaged line ends"),
        (png(640, 480).replace(b"IHDR".hex(), b"IDAT".hex()), "another block comes first"),
    ]
    return [{"data_hex": d, "_name": n} for d, n in rows]


def build():
    return Problem(slug="png_size", title="Read the size of a picture", difficulty="easy",
                   summary="struct, bytes, binary formats", params=["data_hex"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Check the length first, then the fixed parts, and only then believe the numbers:

```python
import struct


def solve(data):
    if len(data) < 24:
        return None
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack_from(">II", data, 16)
    return [width, height]
```

`">II"` reads two numbers of 4 bytes each, beginning at position 16. With `"<II"`, a width of 640 would become 2 147 614 720.

The fixed bytes at the beginning of a file are called its **signature**. Those of PNG are chosen with care. The line breaks `\r\n` and `\n` in it notice if a program has treated the picture as text and "repaired" its line ends. Never trust the ending of the name: a file called `cat.png` can contain anything.

With a real file, `open(path, "rb").read(24)` is all you need to read.

## Records with a length and a checksum
id: py_framing
minutes: 10
summary: Say how long each record is, notice where the file was cut off, and detect damage.
concepts: framing, struct, crc32, crash recovery

A text format needs separators, and then the data must not contain them. Binary formats use another idea: write **how long** the record is, then the record. The reader takes the length first and then knows exactly how many bytes belong to it. This is called framing, and almost every file format and network protocol does it.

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

`struct.Struct` prepares a format that you use often: `HEADER.size` is its length in bytes, and `HEADER.unpack_from(data, pos)` reads it at a position. The tempting alternative, cutting off each finished record with `data = data[n:]`, copies the rest of the file every time.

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
- Write the reading loop for complete, correct records first. Which two sizes tell you where the next record starts?
- Which checks need which bytes? You can't check the sum of a payload that isn't there completely.
- The payload can be damaged, but so can the length. What do you compare it with, before you believe it?
- A file is filled up with zeros. What would your code make of a length of 0?
- There are two kinds of bad records: damage, and nonsense with a correct checksum. Which one ends the replay quietly, and which one raises?
- When exactly may `valid` move forward?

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

## Challenge: Find duplicate files
id: duplicate_files
difficulty: medium
minutes: 25
concepts: challenge, choose the method

A photo collection has grown over the years, and many pictures are in it several times under different names. Write `duplicate_files(folder)`, which finds files with **exactly the same content**.

- Look at all files in the folder and in its subfolders, at any depth.
- Return a list of groups. A group is a sorted list of at least two paths, relative to `folder`, with `/` between the parts, such as `"2024/beach.jpg"`. Sort the groups as well.
- Empty files don't count.
- Files can be larger than memory, so never read a whole file at once. The tests measure your memory.
- Don't read files that can't have a duplicate. Which ones are these? The tests check that too.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `path.rglob("*")` | everything below a folder, at any depth, files and folders |
| `path.is_file()`, `path.stat().st_size` | is it a file, and how many bytes does it have |
| `digest = hashlib.sha256()` | begins a **fingerprint**: 32 bytes that are different for different contents |
| `digest.update(data)` | adds more bytes to it, as often as you like |
| `digest.digest()` | returns the finished fingerprint |

### Hints
- What can you learn about a file without opening it? When does that already prove that two files are different?
- How can you compare a hundred files with each other, without holding their contents and without comparing each pair?
- `path.relative_to(folder).as_posix()` gives the text you need for the result.
- A fingerprint can be fed piece by piece. How large is a piece, and when do you stop?

### Starter
```python
def duplicate_files(folder):
    pass
```

### Solution
```python
import hashlib
from collections import defaultdict
from pathlib import Path


def fingerprint(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            digest.update(chunk)
    return digest.digest()


def groups_by(paths, key):
    """Group the paths by key(path) and keep the groups with at least two."""
    groups = defaultdict(list)
    for path in paths:
        groups[key(path)].append(path)
    return [group for group in groups.values() if len(group) > 1]


def duplicate_files(folder):
    folder = Path(folder)
    files = [path for path in folder.rglob("*") if path.is_file() and path.stat().st_size > 0]
    result = []
    for same_size in groups_by(files, lambda path: path.stat().st_size):
        for same_content in groups_by(same_size, fingerprint):
            result.append(sorted(path.relative_to(folder).as_posix() for path in same_content))
    return sorted(result)
```

### Files
```python file=problem.py
import os
import tempfile
import tracemalloc
from pathlib import Path

from gymkit.spec import Problem


def content(spec):
    """"text", or [size, last byte] for a large file."""
    return spec.encode("utf-8") if isinstance(spec, str) else b"x" * (spec[0] - 1) + bytes([spec[1]])


def reference(files, locked):
    seen = {}
    for name, spec in files.items():
        if content(spec):
            seen.setdefault(content(spec), []).append(name)
    return [sorted(sorted(g) for g in seen.values() if len(g) > 1), "ok"]


def call(module, args):
    files, unique = args
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        for name, spec in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content(spec))
        (root / "empty folder").mkdir()
        # A file that was read has a newer access time only on some systems, so watch open() instead.
        import builtins
        import io
        opened, real = [], io.open

        def watching(file, *a, **k):
            if not isinstance(file, int):
                opened.append(os.path.relpath(os.path.realpath(os.fspath(file)), root).replace(os.sep, "/"))
            return real(file, *a, **k)

        tracemalloc.start()
        builtins.open = io.open = watching
        try:
            got = module.duplicate_files(str(root))
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            builtins.open, io.open = real, real
            tracemalloc.stop()
        needless = sorted(set(opened) & set(unique))
        if needless:
            return [got, f"no need to read {needless}"]
        return [got, "ok" if peak < 4_000_000 else f"used {peak // 1_000_000} MB of memory"]


def cases():
    big = 6_000_000
    rows = [
        ({"a.jpg": "sun", "b.jpg": "sea", "c.jpg": "sun"}, [], "one pair"),
        ({"a.jpg": "sun", "2024/beach.jpg": "sun", "2024/may/x.jpg": "sun", "2023/y.jpg": "rain!", "z.jpg": "rain!"}, [], "folders and three of a kind"),
        ({"a": "", "b": "", "c": "x"}, [], "empty files"),
        ({"a": "one", "b": "three", "c": "fifteen"}, ["a", "b", "c"], "different sizes need no reading"),
        ({"a": "abc", "b": "acb", "c": "bca"}, [], "same size, different content"),
        ({"a": [big, 1], "b": [big, 2], "c": [big, 1]}, [], "large files that differ at the end"),
        ({}, [], "nothing there"),
    ]
    return [{"files": f, "unique": u, "_name": n} for f, u, n in rows]


def build():
    return Problem(slug="duplicate_files", title="Challenge: Find duplicate files", difficulty="medium",
                   summary="challenge, choose the method", params=["files", "unique"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The work goes from cheap to expensive. The size costs almost nothing, and a file whose size nobody else has can't have a duplicate. In most collections, that leaves only a small part to be read.

The rest gets a SHA-256 fingerprint, which is read piece by piece and has 32 bytes, whatever the size of the file. Different contents with the same SHA-256 have never been found.

Comparing files pair by pair also works, but for 100 files of the same size it takes up to 4950 comparisons. A fingerprint as a dict key needs 100 reads.

Grouping happens twice, so it's a function of its own: `groups_by` takes the paths and a key function.

```python
import hashlib
from collections import defaultdict
from pathlib import Path


def fingerprint(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            digest.update(chunk)
    return digest.digest()


def groups_by(paths, key):
    """Group the paths by key(path) and keep the groups with at least two."""
    groups = defaultdict(list)
    for path in paths:
        groups[key(path)].append(path)
    return [group for group in groups.values() if len(group) > 1]


def duplicate_files(folder):
    folder = Path(folder)
    files = [path for path in folder.rglob("*") if path.is_file() and path.stat().st_size > 0]
    result = []
    for same_size in groups_by(files, lambda path: path.stat().st_size):
        for same_content in groups_by(same_size, fingerprint):
            result.append(sorted(path.relative_to(folder).as_posix() for path in same_content))
    return sorted(result)
```

## Review: Saving an upload
id: review_upload
difficulty: hard
minutes: 25
concepts: existing code, code review, security

A web shop lets customers upload pictures. Everything about an upload comes from a stranger: the content, the size **and the file name**. This was the task for an AI assistant:

> Write `save_upload(folder, name, chunks, limit)`. `chunks` is an iterator of `bytes`. Save them as the file `name` in `folder`, and return the number of bytes.
>
> 1. A valid name has 1 to 100 characters. Only the letters `a` to `z` in either case, digits, `.`, `_` and `-` are allowed, and the first character isn't a `.`. For any other name, raise a `ValueError`.
> 2. Never write outside of `folder`.
> 3. If the file already exists, raise a `FileExistsError` and leave the file as it is.
> 4. If there are more than `limit` bytes, raise a `ValueError`. Don't read more chunks than you need to find that out.
> 5. If anything goes wrong, also in the iterator, no part of the file remains.

Read the assistant's code as an attacker would. What could you send to do harm? Then repair it.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `open(path, "xb")` | creates a new file for bytes; raises a `FileExistsError` if there already is one |
| `path.unlink()` | deletes a file |
| `pattern.fullmatch(text)` | matches only if the **whole** text fits |

### Hints
- The code removes `../` from the name. What remains of `....//secret`? What about a name that begins with `/`?
- Is it easier to list everything that is forbidden, or everything that is allowed?
- Between "does the file exist?" and "open it", another upload can create the same file. Is there a way to open that does both at once?
- Follow the lines for an upload that is too large. When is it noticed? What is left in the folder?

### Starter
```python
import os


def save_upload(folder, name, chunks, limit):
    """Securely save an uploaded file."""
    # Sanitize the filename to prevent path traversal
    name = name.replace("../", "")
    path = os.path.join(folder, name)
    # Read the upload
    data = b"".join(chunks)
    # Write the file
    with open(path, "wb") as f:
        f.write(data)
    # Enforce the size limit
    if len(data) > limit:
        raise ValueError("file too large")
    return len(data)
```

### Solution
```python
import re
from pathlib import Path

VALID_NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}")


def save_upload(folder, name, chunks, limit):
    if not VALID_NAME.fullmatch(name):
        raise ValueError(f"invalid file name: {name!r}")
    path = Path(folder) / name
    size = 0
    with open(path, "xb") as f:                 # x: fails if the file already exists
        try:
            for chunk in chunks:
                size += len(chunk)
                if size > limit:
                    raise ValueError(f"more than {limit} bytes")
                f.write(chunk)
        except BaseException:
            path.unlink()
            raise
    return size
```

### Files
```python file=problem.py
import os
import tempfile
from pathlib import Path

from gymkit.spec import Problem

ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
BEFORE = {"uploads/old.jpg": "old", "secret": "keys"}


def reference(name, sizes, limit, breaks):
    files = dict(BEFORE)
    if not (1 <= len(name) <= 100 and set(name) <= ALLOWED and name[0] != "."):
        return ["ValueError", files, "ok"]
    if f"uploads/{name}" in files:
        return ["FileExistsError", files, "ok"]
    if sum(sizes) > limit:
        return ["ValueError", files, "ok"]
    if breaks:
        return ["ConnectionError", files, "ok"]
    files[f"uploads/{name}"] = "x" * sum(sizes)
    return [sum(sizes), files, "ok"]


def call(module, args):
    name, sizes, limit, breaks = args
    taken = []

    def chunks():
        for size in sizes:
            taken.append(size)
            yield b"x" * size
        if breaks:
            raise ConnectionError("lost")

    with tempfile.TemporaryDirectory() as top:
        for file, text in BEFORE.items():
            (Path(top) / file).parent.mkdir(exist_ok=True)
            (Path(top) / file).write_text(text)
        real_name = name.replace("TOP", top)
        try:
            got = module.save_upload(os.path.join(top, "uploads"), real_name, chunks(), limit)
        except (ValueError, OSError) as e:
            got = type(e).__name__
        files = {p.relative_to(top).as_posix(): p.read_text("latin-1") for p in sorted(Path(top).rglob("*")) if p.is_file()}
    needed = next((i + 1 for i in range(len(sizes)) if sum(sizes[:i + 1]) > limit), len(sizes))
    return [got, files, "ok" if len(taken) <= needed else f"read {len(taken)} chunks, {needed} were enough"]


def cases():
    names = ["a.jpg", "A-1_b.tar.gz", "x" * 100, "x" * 101, "", ".", "..", ".hidden", "../secret", "....//secret", "TOP/secret",
             "TOP/new", "a/b.jpg", "..\\secret", "a\u0000.jpg", "a.jpg\n", "é.jpg", "a b.jpg", "a..jpg", "old.jpg"]
    out = [{"name": n, "sizes": [2, 3], "limit": 10, "breaks": False, "_name": f"name {n[:20]!r}"} for n in names]
    out += [{"name": "a.jpg", "sizes": s, "limit": 10, "breaks": b, "_name": n} for s, b, n in [
        ([5, 5], False, "exactly the limit"), ([5, 6], False, "one byte too many"), ([11, 1, 1, 1], False, "stop reading early"),
        ([], False, "an empty upload"), ([5], True, "the connection breaks")]]
    return out + [{"name": "old.jpg", "sizes": [20], "limit": 10, "breaks": False, "_name": "too large, and the file exists"}]


def build():
    return Problem(slug="review_upload", title="Review: Saving an upload", difficulty="hard",
                   summary="existing code, code review, security", params=["name", "sizes", "limit", "breaks"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
| Attack or accident | What the old code does |
|---|---|
| the name `....//secret` | removing `../` from the middle **creates** a new `../`, and the file outside is overwritten |
| the name `/etc/passwd` | `os.path.join` throws the folder away if the second part begins with `/` |
| the name of someone else's picture | overwrites it |
| an endless upload | collects all of it in memory |
| an upload over the limit | writes the file first, then complains and leaves it there |

The repair for the name turns the question around. Don't try to list what is bad. Say exactly what is **allowed**, and refuse the rest. Attackers know more bad names than you do.

`fullmatch` checks the whole name. With `match` and a `$` at the end, `"a.jpg\n"` would be accepted.

Mode `"xb"` lets the operating system check and create the file in one step. With `if path.exists()` before it, two uploads at the same time could both get past the check.

`except BaseException` is right here, since it cleans up and then raises the same exception again.

```python
import re
from pathlib import Path

VALID_NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}")


def save_upload(folder, name, chunks, limit):
    if not VALID_NAME.fullmatch(name):
        raise ValueError(f"invalid file name: {name!r}")
    path = Path(folder) / name
    size = 0
    with open(path, "xb") as f:                 # x: fails if the file already exists
        try:
            for chunk in chunks:
                size += len(chunk)
                if size > limit:
                    raise ValueError(f"more than {limit} bytes")
                f.write(chunk)
        except BaseException:
            path.unlink()
            raise
    return size
```

# 14 · SQL with sqlite3
Professional: SQL from the first SELECT to joins and window functions, in the database that ships with Python.

## Tables, rows and SELECT
id: py_sql_basics
minutes: 11
summary: Describe what you want and let the database find it: create a table, insert rows, filter and sort.
concepts: SQL, tables, SELECT, WHERE, ORDER BY, primary key

> [!NOTE]
> After this chapter you can:
> - store data in tables and get back exactly the rows you need (lab *Find the open invoices*)
> - make several changes count as one (labs *Count page visits in SQLite* and *Challenge: Place an order*)
> - combine tables and rank rows (labs *Total up every customer* and *Report the last good deploy*)
> - keep strangers from running their own SQL (lab *Review: Search for customers*)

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

| Statement | What it does |
|---|---|
| `CREATE TABLE t (a INTEGER, b TEXT)` | makes an empty table |
| `INSERT INTO t VALUES (1, 'x')` | adds a row |
| `SELECT a, b FROM t WHERE a > 1` | returns columns of the rows that fit |
| `UPDATE t SET b = 'y' WHERE a = 1` | changes the rows that fit |
| `DELETE FROM t WHERE a = 1` | removes the rows that fit |

A column has a type. SQLite knows few, and each has its partner in Python:

| SQLite | Python |
|---|---|
| `INTEGER` | `int` |
| `REAL` | `float` |
| `TEXT` | `str` |
| `BLOB` | `bytes` |
| `NULL` | `None` |

Text stands in **single** quotes, and equality is a single `=`. These are the conditions you can write after `WHERE`:

| Condition | True if |
|---|---|
| `a = 1`, `a <> 1`, `a < 1`, `a >= 1` | equal, not equal, smaller, at least |
| `a > 1 AND b = 'x'` | both are true |
| `a > 1 OR b = 'x'` | at least one is true; put it in parentheses if there is an `AND` too |
| `a BETWEEN 1 AND 5` | from 1 to 5, both included |
| `b IN ('x', 'y')` | it's one of these |
| `b LIKE 'D%'` | the text begins with `D`; `%` stands for any characters |
| `a IS NULL`, `a IS NOT NULL` | there's no value, there is one |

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

Without `ORDER BY` the database may return rows in any order it likes. If the order matters, ask for it. `ORDER BY year DESC, title` sorts by the year, the newest first, and by the title where the years are equal.

Forgetting `WHERE` in an `UPDATE` or `DELETE` changes the whole table. Run a `SELECT` with the same condition first and look at what it finds.

## Find the open invoices
id: open_invoices
difficulty: easy
minutes: 12
concepts: SELECT, WHERE, NULL, ORDER BY, LIMIT

A small company keeps its invoices in this table:

```sql
CREATE TABLE invoices (
    id       INTEGER PRIMARY KEY,
    customer TEXT NOT NULL,
    cents    INTEGER NOT NULL,
    paid_on  TEXT               -- such as '2026-03-01', or NULL
)
```

As long as nobody has paid, `paid_on` is `NULL`. Each morning somebody calls the three customers who owe the most.

Write `open_invoices(db)`, which returns `id`, `customer` and `cents` of the unpaid invoices of **at least 5000 cents**. The largest comes first. If two are equal, the one with the smaller `id` comes first. Return at most three rows.

Let the database choose, sort and stop. The result of `fetchall()` has the right form already.

### Hints
- Say the query as a sentence first: which columns, from which table, which rows, in which order, how many?
- How do you ask for a missing value? Remember what `= NULL` finds.
- Two conditions have to be true at the same time. The table in the lesson shows the word for that.
- `ORDER BY` accepts more than one column. Which of the two needs `DESC`?

### Starter
```python
def open_invoices(db):
    return db.execute("SELECT * FROM invoices").fetchall()
```

### Solution
```python
def open_invoices(db):
    return db.execute("""
        SELECT id, customer, cents
        FROM invoices
        WHERE paid_on IS NULL AND cents >= 5000
        ORDER BY cents DESC, id
        LIMIT 3
    """).fetchall()
```

### Files
```python file=problem.py
import sqlite3

from gymkit.spec import Problem


def reference(invoices):
    rows = [[i, c, n] for i, c, n, paid in invoices if paid is None and n >= 5000]
    return sorted(rows, key=lambda r: (-r[2], r[0]))[:3]


def call(module, args):
    (invoices,) = args
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE invoices (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, cents INTEGER NOT NULL, paid_on TEXT)")
        db.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?)", invoices)
        db.commit()
        fetched = [0]

        def count_row(cursor, row):
            fetched[0] += 1
            return row

        db.row_factory = count_row
        got = [list(r) for r in module.open_invoices(db)]
        if fetched[0] > 3:
            raise AssertionError(f"fetched {fetched[0]} rows; let the database return only the three you need")
        return got
    finally:
        db.close()


def cases():
    rows = [
        ([[1, "Ann", 9000, None], [2, "Bo", 7000, "2026-03-01"], [3, "Cy", 12000, None]], "one is paid"),
        ([[1, "Ann", 5000, None], [2, "Bo", 4999, None]], "exactly 5000 counts"),
        ([[1, "Ann", 5100, None], [2, "Bo", 9000, None], [3, "Cy", 8000, None], [4, "Di", 7000, None], [5, "Ed", 10000, None]], "only three"),
        ([[4, "Di", 6000, None], [2, "Bo", 6000, None], [3, "Cy", 6000, None], [1, "Ann", 6000, "2026-01-01"], [5, "Ed", 6000, None]], "equal amounts"),
        ([[1, "Ann", 100000, None], [2, "Bo", 20000, None], [3, "Cy", 9000, None]], "sorted as numbers"),
        ([[1, "Ann", 9000, "2026-03-01"]], "all paid"),
        ([], "no invoices"),
    ]
    return [{"invoices": i, "_name": n} for i, n in rows]


def build():
    return Problem(slug="open_invoices", title="Find the open invoices", difficulty="easy",
                   summary="SELECT, WHERE, NULL, ORDER BY, LIMIT", params=["invoices"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The query follows the sentence in the task, one line for each part:

```python
def open_invoices(db):
    return db.execute("""
        SELECT id, customer, cents
        FROM invoices
        WHERE paid_on IS NULL AND cents >= 5000
        ORDER BY cents DESC, id
        LIMIT 3
    """).fetchall()
```

- `paid_on = NULL` is never true, not even for a `NULL`. You'd get an empty list and no error.
- `ORDER BY cents DESC, id` sorts by the amount, and by `id` only where the amounts are equal. `DESC` belongs to one column, so `id` still goes upwards.
- `LIMIT` cuts after sorting. That's why you get the three largest and not any three.

`SELECT *` returns all columns in the order of the table. In a program, name the columns you want. Then a new column in the table doesn't change your result.

## Parameters, transactions and upserts
id: py_sqlite
minutes: 11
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

| If the key exists already | Write |
|---|---|
| raise an `IntegrityError` | `INSERT INTO t VALUES (?, ?)` |
| keep the old row and go on | `INSERT INTO t VALUES (?, ?) ON CONFLICT (sku) DO NOTHING` |
| change the old row | `INSERT INTO t VALUES (?, ?) ON CONFLICT (sku) DO UPDATE SET ...` |

`db.execute(...)` returns a cursor, and its `rowcount` says how many rows the statement has added or changed. After `DO NOTHING` it's 1 for a new row and 0 for a known one. SQLite also has the shorter form `INSERT OR IGNORE INTO t ...`. It skips rows that break other rules too, such as `NOT NULL`, so check your values first.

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
- What are the two cases for a path? The lesson has one statement that handles both, without asking first.
- In the update part, there are two values for each column: the one in the table, and the one you tried to insert. What are they called?
- Which of the two timestamps should win? SQLite has a function that returns the larger of two values.
- What makes a whole batch count or not count? And what makes the change visible for others?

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
minutes: 12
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

You write the parts of a query in a fixed order, but the database works through them in another one. That explains many error messages:

| Step | Part | What happens |
|---|---|---|
| 1 | `FROM`, `JOIN ... ON` | rows are read and combined |
| 2 | `WHERE` | single rows are thrown out |
| 3 | `GROUP BY` | the rest is collapsed into groups |
| 4 | `HAVING` | whole groups are thrown out |
| 5 | `SELECT` | the result columns are calculated |
| 6 | `ORDER BY`, `LIMIT` | the result is sorted and cut |

`WHERE COUNT(*) > 1` can't work, for example: in step 2 there are no groups yet. Write `HAVING COUNT(*) > 1` instead.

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

With a `LEFT JOIN`, the place of a condition matters. Suppose you want all sensors, but only readings above 4:

| Condition on the right table | Sensor `c`, which has no readings |
|---|---|
| `... LEFT JOIN readings r ON r.sensor = s.name AND r.value > 4` | stays, with `NULL` |
| `... LEFT JOIN readings r ON r.sensor = s.name WHERE r.value > 4` | is gone, because `NULL > 4` isn't true |

`AS` gives a result column a name, as in `COUNT(r.at) AS n`. You can use it in `ORDER BY n DESC`.

`sensors s` gives the table a short name for this query.

An **index** is a sorted copy of some columns with pointers to the rows, like the index of a book. With it, the database finds the readings of one sensor by binary search. Without it, it reads the whole table.

Resist the temptation to fetch all sensors and then run one query per sensor in a loop. Every query costs a trip to the database. With 500 sensors that's 501 trips, for something a join does in one.

## Total up every customer
id: customer_totals
difficulty: medium
minutes: 20
concepts: LEFT JOIN, GROUP BY, COALESCE

A shop has two tables:

```sql
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders (
    id       INTEGER PRIMARY KEY,
    customer INTEGER NOT NULL,          -- the id of the customer
    cents    INTEGER NOT NULL,
    state    TEXT NOT NULL              -- 'paid', 'open' or 'cancelled'
);
```

Write `customer_totals(db)`. It returns one row `(name, orders, cents)` for **every** customer: how many **paid** orders they have, and the sum of these.

- A customer without a paid order is in the list too, with 0 and 0.
- Two customers can have the same name. They are two rows.
- The largest sum comes first. Equal ones go by name, then by the customer's `id`.
- Run **one** query. The grader counts.

### Hints
- Begin with the names and all orders side by side, without grouping. Look at the result: which customers are missing?
- Which kind of join keeps a customer without orders? What stands in the columns of the order then?
- Put `state = 'paid'` after `WHERE`, and look at a customer who has only cancelled orders. Where else can the condition go?
- What do you group by, if two people are called Ann?
- `SUM` of nothing isn't 0. Which function from the lesson replaces it?

### Starter
```python
def customer_totals(db):
    return db.execute("""
        SELECT c.name, COUNT(*), SUM(o.cents)
        FROM customers c JOIN orders o ON o.customer = c.id
        GROUP BY c.name
    """).fetchall()
```

### Solution
```python
def customer_totals(db):
    return db.execute("""
        SELECT c.name, COUNT(o.id), COALESCE(SUM(o.cents), 0) AS total
        FROM customers c
        LEFT JOIN orders o ON o.customer = c.id AND o.state = 'paid'
        GROUP BY c.id
        ORDER BY total DESC, c.name, c.id
    """).fetchall()
```

### Files
```python file=problem.py
import sqlite3

from gymkit.spec import Problem

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL);
"""


def reference(customers, orders):
    rows = []
    for i, name in customers:
        paid = [cents for _, customer, cents, state in orders if customer == i and state == "paid"]
        rows.append((-sum(paid), name, i, len(paid)))
    return [[name, n, -minus] for minus, name, _, n in sorted(rows)]


def call(module, args):
    customers, orders = args
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO customers VALUES (?, ?)", customers)
        db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders)
        db.commit()
        queries = []
        db.set_trace_callback(queries.append)
        got = [list(r) for r in module.customer_totals(db)]
        db.set_trace_callback(None)
        if len(queries) > 1:
            raise AssertionError(f"ran {len(queries)} queries; one is enough")
        return got
    finally:
        db.close()


def cases():
    two = [[1, "Ann"], [2, "Bo"]]
    rows = [
        (two, [[1, 1, 500, "paid"], [2, 1, 700, "paid"], [3, 2, 900, "paid"]], "two customers"),
        (two, [[1, 1, 500, "paid"]], "a customer without orders"),
        (two, [[1, 1, 500, "paid"], [2, 1, 800, "open"], [3, 2, 900, "cancelled"]], "only paid orders count"),
        ([[1, "Ann"], [2, "Bo"], [3, "Ann"]], [[1, 1, 500, "paid"], [2, 3, 900, "paid"], [3, 3, 100, "paid"]], "two people called Ann"),
        ([[3, "Ann"], [2, "Cy"], [1, "Ann"], [4, "Bo"]], [[1, 3, 100, "paid"], [2, 1, 50, "paid"], [3, 1, 50, "paid"], [4, 2, 100, "paid"], [5, 4, 100, "paid"]], "equal sums"),
        (two, [[1, 2, 0, "paid"]], "a free order is an order"),
        (two, [], "no orders at all"),
        ([], [], "no customers"),
    ]
    return [{"customers": c, "orders": o, "_name": n} for c, o, n in rows]


def build():
    return Problem(slug="customer_totals", title="Total up every customer", difficulty="medium",
                   summary="LEFT JOIN, GROUP BY, COALESCE", params=["customers", "orders"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Every detail of the query answers one line of the task:

```python
def customer_totals(db):
    return db.execute("""
        SELECT c.name, COUNT(o.id), COALESCE(SUM(o.cents), 0) AS total
        FROM customers c
        LEFT JOIN orders o ON o.customer = c.id AND o.state = 'paid'
        GROUP BY c.id
        ORDER BY total DESC, c.name, c.id
    """).fetchall()
```

| Detail | Without it |
|---|---|
| `LEFT JOIN` | customers without orders are missing |
| `o.state = 'paid'` after `ON` | in `WHERE`, it throws out customers without a paid order: their `o.state` is `NULL` |
| `COUNT(o.id)` | `COUNT(*)` gives 1 for a customer without orders |
| `COALESCE(..., 0)` | the sum of nothing is `NULL` |
| `GROUP BY c.id` | grouping by the name makes one person out of two |

The third column got a name with `AS total`, so that `ORDER BY` can use it.

`SELECT c.name` with `GROUP BY c.id` is fine, since an `id` has exactly one name. SQLite would also let you select a column that has several values in the group, and then it picks one of them. Many other databases refuse that, and they're right.

## Rank rows with window functions
id: py_sql_windows
minutes: 10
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

Numbering is only one of them. These are used most:

| Function | The new column holds |
|---|---|
| `ROW_NUMBER() OVER (PARTITION BY sensor ORDER BY at)` | the position inside the group |
| `COUNT(*) OVER (PARTITION BY sensor)` | the size of the group, the same in each of its rows |
| `SUM(value) OVER (PARTITION BY sensor ORDER BY at)` | the running total up to this row |
| `LAG(value) OVER (PARTITION BY sensor ORDER BY at)` | the value of the row before, or `NULL` in the first one |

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
- Solve it with two queries first. What do you need to know about each service, before you can count its failures?
- Give the first query a name with `WITH`, so that the second one can use it like a table.
- What happens in your join to a service that never had a success? Which kind of join keeps it?
- For such a service, the time of the last success is `NULL`. What is `at > NULL`? How do you count its rows anyway?
- The version is in one particular row of the group. How can a condition inside `MAX` pick it out?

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

## Challenge: Place an order
id: place_order
difficulty: hard
minutes: 30
concepts: challenge, choose the method

A shop keeps its data in SQLite:

```sql
CREATE TABLE products (name TEXT PRIMARY KEY, price INTEGER NOT NULL, stock INTEGER NOT NULL);
CREATE TABLE orders   (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, total INTEGER NOT NULL);
CREATE TABLE lines    (order_id INTEGER NOT NULL, product TEXT NOT NULL, amount INTEGER NOT NULL);
```

Write `place_order(conn, customer, items)`. `items` is a list of `[product, amount]`, and the same product can appear more than once.

- If everything is available: reduce the stock, save the order with its total price, save one row in `lines` for **each product** with its complete amount, and return the order's `id`.
- If a product doesn't exist or there isn't enough of it, raise a `ValueError` that contains the product's name. Then **nothing** in the database has changed.
- An empty order, or an amount below 1, is a `ValueError` too.
- When the function returns, the changes are committed. Another connection to the same database can see them.
- The names of customers and products can contain any characters.

`conn` is a normal `sqlite3` connection, without an open transaction.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `conn.execute(...).rowcount` | how many rows an `UPDATE` has changed |
| `conn.execute(...).lastrowid` | the `id` that a new row got from an `INSERT` |

### Hints
- What can go wrong after the first product has already been reduced? What makes several changes belong together?
- What if the list has 3 teas and later 3 more, and there are 5 in stock?
- `UPDATE ... WHERE name = ? AND stock >= ?` checks and changes in one step. How do you find out whether it changed a row?

### Starter
```python
def place_order(conn, customer, items):
    pass
```

### Solution
```python
from collections import Counter


def place_order(conn, customer, items):
    amounts = Counter()
    for product, amount in items:
        if amount < 1:
            raise ValueError(f"bad amount for {product}: {amount}")
        amounts[product] += amount
    if not amounts:
        raise ValueError("an order needs at least one product")

    with conn:                                  # commits at the end, or undoes everything
        total = 0
        for product, amount in amounts.items():
            changed = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE name = ? AND stock >= ?",
                (amount, product, amount),
            ).rowcount
            if changed == 0:
                raise ValueError(f"not available: {product}")
            (price,) = conn.execute("SELECT price FROM products WHERE name = ?", (product,)).fetchone()
            total += price * amount
        order_id = conn.execute("INSERT INTO orders (customer, total) VALUES (?, ?)", (customer, total)).lastrowid
        conn.executemany(
            "INSERT INTO lines (order_id, product, amount) VALUES (?, ?, ?)",
            [(order_id, product, amount) for product, amount in amounts.items()],
        )
    return order_id
```

### Files
```python file=problem.py
import os
import sqlite3
import tempfile
from collections import Counter

from gymkit.spec import Problem

SCHEMA = """
CREATE TABLE products (name TEXT PRIMARY KEY, price INTEGER NOT NULL, stock INTEGER NOT NULL);
CREATE TABLE orders   (id INTEGER PRIMARY KEY, customer TEXT NOT NULL, total INTEGER NOT NULL);
CREATE TABLE lines    (order_id INTEGER NOT NULL, product TEXT NOT NULL, amount INTEGER NOT NULL);
"""


def reference(products, orders):
    stock = {n: [p, s] for n, p, s in products}
    placed, lines, out = [], [], []
    for customer, items in orders:
        amounts = Counter()
        for product, amount in items:
            amounts[product] += amount
        bad = [p for p, a in amounts.items() if p not in stock or stock[p][1] < a]
        if not items or min(a for _, a in items) < 1:
            out.append("ValueError")
        elif bad:
            out.append("ValueError with the name")
        else:
            for p, a in amounts.items():
                stock[p][1] -= a
                lines.append([len(placed) + 1, p, a])
            placed.append([len(placed) + 1, customer, sum(stock[p][0] * a for p, a in amounts.items())])
            out.append(len(placed))
    return [out, sorted([n, p, s] for n, (p, s) in stock.items()), placed, sorted(lines)]


def call(module, args):
    products, orders = args
    want = reference(products, orders)[0]
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "shop.db")
        conn = sqlite3.connect(path)
        other = sqlite3.connect(path)
        try:
            conn.executescript(SCHEMA)
            conn.executemany("INSERT INTO products VALUES (?, ?, ?)", products)
            conn.commit()
            out = []
            for (customer, items), expected in zip(orders, want):
                try:
                    out.append(module.place_order(conn, customer, items))
                except ValueError as e:
                    named = any(str(p) in str(e) for p, _ in items)
                    out.append(expected if expected == "ValueError" or (expected == "ValueError with the name" and named) else f"ValueError: {e}")
            rows = [[list(r) for r in other.execute(q)] for q in (
                "SELECT name, price, stock FROM products ORDER BY name", "SELECT id, customer, total FROM orders ORDER BY id",
                "SELECT order_id, product, amount FROM lines ORDER BY order_id, product, amount")]
            return [out, *rows]
        finally:
            other.close()
            conn.close()


def cases():
    shop = [["milk", 120, 1], ["salt", 90, 10], ["tea", 300, 5]]
    rows = [
        ([["Ann", [["tea", 2], ["salt", 1]]]], "one order"),
        ([["Ann", [["tea", 2], ["milk", 2]]], ["Bob", [["tea", 5]]]], "not enough of the second product"),
        ([["Ann", [["tea", 2], ["rice", 1]]]], "an unknown product"),
        ([["Ann", [["tea", 3], ["tea", 3]]]], "the same product twice, too many"),
        ([["Ann", [["tea", 2], ["salt", 1], ["tea", 3]]]], "the same product twice, just enough"),
        ([["Ann", []], ["Ann", [["tea", 0]]], ["Ann", [["tea", 1], ["salt", -5]]]], "empty and bad amounts"),
        ([["Ann", [["tea", 5]]], ["Bob", [["tea", 1]]], ["Cy", [["salt", 1]]]], "sold out for the next one"),
        ([["Rob'); DROP TABLE orders;--", [["tea", 1]]]], "strange customer name"),
    ]
    out = [{"products": shop, "orders": o, "_name": n} for o, n in rows]
    return out + [{"products": [["d'Or \"x\"", 5, 2]], "orders": [["Zoë", [["d'Or \"x\"", 2]]]], "_name": "strange product name"}]


def build():
    return Problem(slug="place_order", title="Challenge: Place an order", difficulty="hard",
                   summary="challenge, choose the method", params=["products", "orders"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
All changes stand inside one `with conn:` block. It commits at the end. If an exception leaves the block, it undoes everything since the beginning of the transaction, including products that were already reduced.

The input is checked **before** the block. What can be decided without the database needs no transaction.

`UPDATE ... AND stock >= ?` checks and changes in one step. `rowcount` tells you whether a row was changed. If you first read the stock with `SELECT` and reduce it afterwards, another connection can buy the last piece between the two.

Adding up the amounts first gives one row per product, and it also handles the order with 3 teas and 3 more.

```python
from collections import Counter


def place_order(conn, customer, items):
    amounts = Counter()
    for product, amount in items:
        if amount < 1:
            raise ValueError(f"bad amount for {product}: {amount}")
        amounts[product] += amount
    if not amounts:
        raise ValueError("an order needs at least one product")

    with conn:                                  # commits at the end, or undoes everything
        total = 0
        for product, amount in amounts.items():
            changed = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE name = ? AND stock >= ?",
                (amount, product, amount),
            ).rowcount
            if changed == 0:
                raise ValueError(f"not available: {product}")
            (price,) = conn.execute("SELECT price FROM products WHERE name = ?", (product,)).fetchone()
            total += price * amount
        order_id = conn.execute("INSERT INTO orders (customer, total) VALUES (?, ?)", (customer, total)).lastrowid
        conn.executemany(
            "INSERT INTO lines (order_id, product, amount) VALUES (?, ?, ?)",
            [(order_id, product, amount) for product, amount in amounts.items()],
        )
    return order_id
```

## Review: Search for customers
id: review_customer_search
difficulty: medium
minutes: 20
concepts: existing code, code review, security

The support team searches for customers by a part of their name. This was the task for an AI assistant:

> Write `find_customers(conn, text, sort, limit)`. The table is `customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT)`. Return `[id, name]` for each customer whose name contains `text`, whether the letters are upper or lower case. `sort` is `"name"`, `"city"` or `"id"`, and any other value raises a `ValueError`. Customers with the same name or city are ordered by `id`. Return at most `limit` rows.
>
> `text` comes directly from a search box. All characters in it stand for themselves.

The assistant's code finds Ann. It also gives away the whole table to anybody who knows a little SQL. Find out how, and repair it.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `name LIKE '%an%'` | true if `an` is anywhere in the name; `%` stands for any characters, `_` for exactly one; ASCII letters match in either case |
| `LIKE ? ESCAPE '\'` | a backslash before `%`, `_` or `\` makes it an ordinary character |
| `instr(a, b)` | the position of `b` in `a`, or 0; it tells upper from lower case |
| `lower(a)` | the text in lower case |

### Hints
- Which SQL does the code send for the text `x' OR 1=1 --`? Write it down.
- A `?` keeps values apart from the SQL. Can it stand for the name of a column? What else can you do with a value that may only be one of three?
- What does `%` mean in a `LIKE`? What should happen if somebody searches for `100%`?
- The table shows two ways to search for exactly the text that was typed. Either one works.

### Starter
```python
def find_customers(conn, text, sort, limit):
    """Search customers by name. Input is escaped for safety."""
    # Escape quotes to prevent SQL injection
    text = text.replace('"', '""')
    query = f"SELECT id, name FROM customers WHERE name LIKE '%{text}%' ORDER BY {sort}"
    rows = conn.execute(query).fetchall()
    return [list(row) for row in rows][:limit]
```

### Solution
```python
ORDER_BY = {"name": "name, id", "city": "city, id", "id": "id"}


def find_customers(conn, text, sort, limit):
    if sort not in ORDER_BY:
        raise ValueError(f"cannot sort by {sort!r}")
    pattern = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rows = conn.execute(
        "SELECT id, name FROM customers WHERE name LIKE ? ESCAPE '\\' "
        f"ORDER BY {ORDER_BY[sort]} LIMIT ?",   # only our own texts from ORDER_BY get in here
        (f"%{pattern}%", limit),
    )
    return [list(row) for row in rows]
```

### Files
```python file=problem.py
import sqlite3

from gymkit.spec import Problem

PEOPLE = [[1, "Ann", "Rome"], [2, "bob", "Oslo"], [3, "Hannah", "Bern"], [4, "100% Tea", "Oslo"], [5, "a_b", "Rome"],
          [6, "O'Neil", "Bern"], [7, "Ann", "Bern"], [8, "back\\slash", "Rome"], [9, "axb", "Oslo"], [10, "say \"hi\"", "Oslo"]]


def reference(text, sort, limit):
    if sort not in ("name", "city", "id"):
        return "ValueError"
    key = {"name": lambda p: (p[1], p[0]), "city": lambda p: (p[2], p[0]), "id": lambda p: p[0]}[sort]
    return [p[:2] for p in sorted(PEOPLE, key=key) if text.lower() in p[1].lower()][:limit]


def call(module, args):
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT)")
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", PEOPLE)
        return [list(row) for row in module.find_customers(conn, *args)]
    except ValueError:
        return "ValueError"
    except sqlite3.Error as e:
        return f"{type(e).__name__}: {e}"
    finally:
        conn.close()


def cases():
    rows = [("ann", "id", 10), ("ANN", "name", 10), ("", "city", 4), ("", "city", 0), ("x' OR 1=1 --", "id", 10), ("O'Neil", "id", 10),
            ("%", "id", 10), ("_", "id", 10), ("\\", "id", 10), ("\"", "id", 10), ("100%", "id", 10), ("ann", "name", 1),
            ("ann", "city DESC", 10), ("ann", "id; DROP TABLE customers", 10), ("ann", "", 10), ("ann", "rowid", 10), ("zzz", "name", 5)]
    return [{"text": t, "sort": s, "limit": n} for t, s, n in rows]


def build():
    return Problem(slug="review_customer_search", title="Review: Search for customers", difficulty="medium",
                   summary="existing code, code review, security", params=["text", "sort", "limit"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
For the text `x' OR 1=1 --`, the old code sends this:

```sql
SELECT id, name FROM customers WHERE name LIKE '%x' OR 1=1 --%' ORDER BY id
```

`1=1` is true for every row, and `--` turns the rest into a comment. This attack is called **SQL injection**. The code doubles `"`, but texts in SQL stand between `'`. Escaping by hand goes wrong in ways like this one, so don't do it at all.

| Part of the query | How to do it safely |
|---|---|
| a value | a `?`, always |
| a column name or an order | look it up in a dict of your own texts |
| `%` and `_` inside a `LIKE` | `ESCAPE`, or use `instr(lower(name), lower(?)) > 0` instead |

`LIMIT` belongs into the query. Otherwise the database collects a million rows, and you throw nearly all of them away. The second sort key, `id`, gives customers with the same name a fixed order.

```python
ORDER_BY = {"name": "name, id", "city": "city, id", "id": "id"}


def find_customers(conn, text, sort, limit):
    if sort not in ORDER_BY:
        raise ValueError(f"cannot sort by {sort!r}")
    pattern = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rows = conn.execute(
        "SELECT id, name FROM customers WHERE name LIKE ? ESCAPE '\\' "
        f"ORDER BY {ORDER_BY[sort]} LIMIT ?",   # only our own texts from ORDER_BY get in here
        (f"%{pattern}%", limit),
    )
    return [list(row) for row in rows]
```

# 15 · Project 2 · A log analyzer
Professional project: download a web server's log, store it in SQLite, report slow pages, and package the program with automated checks.

## Fetch data over HTTP
id: py_http_client
minutes: 16
summary: Ask a web server for data, and be ready for slow answers, errors and answers that are far too large.
concepts: HTTP, urllib, status codes, timeout, retry, JSON

> [!NOTE]
> After this chapter you can:
> - load data from a web server and handle its failures (lab *Download a log safely*)
> - find the places where a program trusts a stranger
> - import a file again and again without counting anything twice (lab *Import a log*)
> - answer questions about the stored data with one query (lab *Challenge: Find the slow pages*)
> - package a program so that others can install it, and have every change checked automatically

A shop's website writes one line for each request into a log. Somebody asks: "Which pages are slow, and which ones fail?" In this chapter you write a program that answers:

```text
$ loglens import https://shop.example/logs/web.log
51234 added, 0 known, 3 bad
$ loglens report --limit 2
 p95 ms  errors  requests  page
   1200      17      1840  /pay
     35       0     20311  /cart
```

First you have to get the log. Browsers and servers talk to each other in **HTTP**. The client sends a **request**, the server sends a **response**:

| Part | In the request | In the response |
|---|---|---|
| first line | method and address: `GET /logs/web.log` | status: `200 OK` |
| headers | `Authorization: Bearer ...` | `Content-Type: text/plain` |
| body | empty for a `GET` | the data, as bytes |

The method says what you want: `GET` means "give me something", and `POST` means "take this". What you send with a `POST` goes into the body.

The first digit of the status tells you what kind of answer it is:

| Status | Meaning | What you do |
|---|---|---|
| 200 to 299 | it worked | use the body |
| 300 to 399 | it's somewhere else | `urllib` goes there by itself |
| 400 to 499 | your request is wrong: 404 not found, 401 who are you? | repair the request; trying again doesn't help |
| 429 | too many requests | wait, then try again |
| 500 to 599 | the server has a problem | wait, then try again |

What arrives is only bytes, and you can read them. This program takes a response apart, as it comes from the network:

```python
import json

received = (b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: 31\r\n"
            b"\r\n"
            b'{"city": "Oslo", "celsius": -3}')


def read_response(data):
    head, _, body = data.partition(b"\r\n\r\n")  # an empty line ends the headers
    first, *lines = head.decode("ascii").split("\r\n")
    status = int(first.split()[1])              # "HTTP/1.1 200 OK"
    headers = {}
    for line in lines:
        name, _, value = line.partition(":")
        headers[name.lower()] = value.strip()
    return status, headers, body


status, headers, body = read_response(received)
assert headers["content-type"] == "application/json"
assert len(body) == int(headers["content-length"])   # everything has arrived
print(status, json.loads(body)["celsius"])
```

The program prints `200 -3`.

A request looks much the same: a line such as `GET /oslo HTTP/1.1`, some headers, an empty line. In your programs a library does this work.

**Now over a real connection.** `urllib.request` comes with Python. The next program starts a small server of its own, so it needs no internet. It can't run on this page, because a browser doesn't let a page start a server. Save it as `weather.py` and type `python3 weather.py` in the terminal (`py weather.py` on Windows), as in chapter 1:

```text
# weather.py
import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


class Weather(BaseHTTPRequestHandler):
    """The other side. You'll write a server yourself in chapter 18."""

    def do_GET(self):
        found = self.path == "/oslo"
        self.send_response(200 if found else 404)
        self.end_headers()
        self.wfile.write(b'{"city": "Oslo", "celsius": -3}' if found else b"no such city")

    def log_message(self, *args):
        pass                                    # don't write a line per request


def get_json(url):
    with urllib.request.urlopen(url, timeout=5) as response:
        return json.loads(response.read())


server = HTTPServer(("127.0.0.1", 0), Weather)  # port 0: take any free one
threading.Thread(target=server.serve_forever, daemon=True).start()
address = f"http://127.0.0.1:{server.server_port}"

print(get_json(address + "/oslo")["celsius"], end=" ")
try:
    get_json(address + "/atlantis")
except urllib.error.HTTPError as e:
    print("status", e.code)
server.shutdown()
server.server_close()
```

It prints `-3 status 404`.

`urlopen` raises an `HTTPError` for a status of 400 and more. If there is no answer at all, you get a `URLError` or a `TimeoutError`. All three are kinds of `OSError`.

**A network fails in more ways than a file.** Three habits make a program that keeps running:

| Habit | Without it |
|---|---|
| Always set a `timeout`. | A server that never answers stops your program forever. |
| Read with a limit: `response.read(MAX + 1)`. | An answer of 50 GB fills your memory. |
| Try again after a temporary failure, a few times, with growing waits. | One hiccup at night, and the report is missing. |

The waits usually double: 1, 2, 4 seconds. That gives a server in trouble time to recover. If a thousand programs asked again at once, they'd keep it down.

Try again only what is safe to do twice. Reading is. "Pay 20 euros" isn't, unless the server can recognize the second attempt.

Many people use the package `requests` or `httpx` for this. The habits are the same there.

## Download a log safely
id: download_log
difficulty: medium
minutes: 25
concepts: HTTP, retry, error handling, secrets

Write `download_log(url, token, get, sleep)`, which returns the text of a log.

Two parameters are functions. The program passes real ones, and the tests pass their own, so nobody has to wait or needs a network:

- `get(url, headers)` sends one request and returns `(status, headers, body)`. `status` is a number, `headers` is a dict with lower-case names, and `body` is `bytes`. If there is no answer, it raises an `OSError`.
- `sleep(seconds)` waits.

These are the rules:

1. Only addresses that begin with `https://` are allowed. For any other, raise a `DownloadError` without sending anything.
2. Send the header `Authorization` with the value `Bearer TOKEN`. If `token` is `None`, send no headers.
3. Status 200: return the body as text. It's in UTF-8. Bytes that aren't valid become the character `�`.
4. For an `OSError`, a 429 or any status from 500 to 599, try again. There are at most **4 attempts**, and before the second, third and fourth one you wait 1, 2 and 4 seconds.
5. If a 429 or 503 has the header `retry-after` with a whole number, wait that many seconds instead, but never more than 60. If it's something else, ignore it.
6. For any other status, raise a `DownloadError` at once. Do so after the fourth failure too.
7. The token must **never** appear in the message of an error. Error messages end up in logs, and there, everybody can read them. Beware: the server's own answer or an `OSError` may contain it.

`DownloadError` is in the editor.

### Hints
- Write the version with a single attempt first. Which three results can one attempt have: done, hopeless, try again?
- After the fourth failure, do you still wait? What does your loop do in the last round?
- `retry-after` can be `"7"`, `"soon"`, `"-5"` or a date. Which of them are whole numbers that make sense?
- For rule 7: what do you know for certain about a text that you've put together yourself from a number?

### Starter
```python
class DownloadError(Exception):
    pass


def download_log(url, token, get, sleep):
    status, headers, body = get(url, {"Authorization": f"Bearer {token}"})
    return body.decode("utf-8")
```

### Solution
```python
class DownloadError(Exception):
    pass


WAITS = [1, 2, 4]


def waiting_time(status, headers, default):
    asked = headers.get("retry-after", "")
    if status in (429, 503) and asked.isascii() and asked.isdigit():
        return min(int(asked), 60)
    return default


def download_log(url, token, get, sleep):
    if not url.startswith("https://"):
        raise DownloadError("only https addresses are allowed")
    request_headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    for attempt in range(len(WAITS) + 1):
        try:
            status, headers, body = get(url, request_headers)
        except OSError as e:
            status, headers = None, {}
            reason = type(e).__name__           # the text of the exception may contain the token
        else:
            if status == 200:
                return body.decode("utf-8", errors="replace")
            reason = f"status {status}"
            if status != 429 and not 500 <= status <= 599:
                raise DownloadError(reason)
        if attempt < len(WAITS):
            sleep(waiting_time(status, headers, WAITS[attempt]))
    raise DownloadError(f"gave up after {len(WAITS) + 1} attempts: {reason}")
```

### Files
```python file=problem.py
from gymkit.spec import Problem

TOKEN = "s3cret-t0ken"


def reference(url, token, answers):
    log = []
    if url[:8] != "https://":
        return ["DownloadError", log]
    for i in range(4):
        log.append(["get", url, [["Authorization", "Bearer " + token]] if token is not None else []])
        kind, *rest = answers[i]
        if kind == 200:
            return [bytes(rest[1]).decode("utf-8", "replace"), log]
        if kind != "OSError" and kind != 429 and kind // 100 != 5:
            return ["DownloadError", log]
        if i < 3:
            after = rest[0].get("retry-after", "") if kind in (429, 503) else ""
            wise = after != "" and all(c in "0123456789" for c in after)
            log.append(["sleep", min(60, int(after)) if wise else 2 ** i])
    return ["DownloadError", log]


def call(module, args):
    url, token, answers = args
    log, left = [], list(answers)

    def get(address, headers):
        log.append(["get", address, sorted([k, v] for k, v in headers.items())])
        if not left:
            raise RuntimeError("more than the allowed attempts")
        kind, *rest = left.pop(0)
        if kind == "OSError":
            raise ConnectionError(f"cannot send {headers}")
        return kind, dict(rest[0]), bytes(rest[1])

    try:
        result = module.download_log(url, token, get, lambda s: log.append(["sleep", s]))
    except module.DownloadError as e:
        result = "the token is in the error message" if TOKEN in str(e) else "DownloadError"
    return [result, log]


def cases():
    url = "https://shop.example/web.log"
    ok = [200, {}, list("GET /café 200\n".encode("utf-8"))]
    leak = [401, {}, list(f"bad token {TOKEN}".encode())]

    def bad(status, after=None):
        return [status, {} if after is None else {"retry-after": after}, list(b"oops")]

    rows = [
        (url, TOKEN, [ok], "it works"),
        (url, None, [ok], "without a token"),
        ("http://shop.example/web.log", TOKEN, [ok], "not https"),
        ("file:///etc/passwd", None, [ok], "a file instead of a web address"),
        (url, TOKEN, [bad(503), ["OSError"], bad(500), ok], "the fourth attempt works"),
        (url, TOKEN, [bad(503)] * 4 + [ok], "four failures"),
        (url, TOKEN, [["OSError"]] * 5, "no answer at all"),
        (url, TOKEN, [bad(404), ok], "not found"),
        (url, TOKEN, [leak, ok], "a wrong token"),
        (url, TOKEN, [bad(429, "7"), bad(503, "3600"), ok], "the server says how long"),
        (url, TOKEN, [bad(429, "soon"), bad(429, "-5"), bad(503, "1.5"), ok], "a strange waiting time"),
        (url, TOKEN, [bad(500, "9"), bad(429, "0"), ok], "zero, and a status without this rule"),
        (url, TOKEN, [bad(302), ok], "a redirect"),
        (url, None, [[200, {}, [97, 255, 98]]], "bytes that aren't UTF-8"),
        (url, None, [[200, {}, []]], "an empty log"),
    ]
    return [{"url": u, "token": t, "answers": a, "_name": n} for u, t, a, n in rows]


def build():
    return Problem(slug="download_log", title="Download a log safely", difficulty="medium",
                   summary="HTTP, retry, error handling, secrets", params=["url", "token", "answers"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Each attempt ends in one of three ways: the text is there, it's hopeless, or it's worth another try. The code has one place for each.

Rule 7 is kept by building the message only from things you know: the number of the status and the name of the exception's class. If you write `f"failed: {e}"`, you pass on a text that somebody else has put together.

Passing `get` and `sleep` as parameters is called **dependency injection**. The function doesn't create its connections to the outside, it receives them. The test then plays a server that fails three times, and it takes no time at all.

Redirects are refused here on purpose. If you followed one, you'd send the token to an address that somebody else has chosen.

```python
class DownloadError(Exception):
    pass


WAITS = [1, 2, 4]


def waiting_time(status, headers, default):
    asked = headers.get("retry-after", "")
    if status in (429, 503) and asked.isascii() and asked.isdigit():
        return min(int(asked), 60)
    return default


def download_log(url, token, get, sleep):
    if not url.startswith("https://"):
        raise DownloadError("only https addresses are allowed")
    request_headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    for attempt in range(len(WAITS) + 1):
        try:
            status, headers, body = get(url, request_headers)
        except OSError as e:
            status, headers = None, {}
            reason = type(e).__name__           # the text of the exception may contain the token
        else:
            if status == 200:
                return body.decode("utf-8", errors="replace")
            reason = f"status {status}"
            if status != 429 and not 500 <= status <= 599:
                raise DownloadError(reason)
        if attempt < len(WAITS):
            sleep(waiting_time(status, headers, WAITS[attempt]))
    raise DownloadError(f"gave up after {len(WAITS) + 1} attempts: {reason}")
```

## Never trust what comes from outside
id: py_security
minutes: 13
summary: Find the places where data from strangers enters your program, and handle secrets with care.
concepts: security, validation, pickle, secrets, injection, path traversal

The log lines are written by a server, but what's in them comes from visitors. Anybody on the internet can ask for a page named `/<script>` or send a line break. Before you store a single line, ask two questions about your program: **where does data from strangers come in**, and **what could it make the program do?**

The dangerous moment is always the same. A text that should be *data* is read as a *command*:

| Your program | A stranger sends | Then | Do this instead |
|---|---|---|---|
| builds SQL with an f-string | `x' OR 1=1 --` | gets the whole table | `?` and a tuple |
| puts a name into a web page | `<script>...` | runs code in other people's browsers | `html.escape` |
| opens `folder + "/" + name` | `../../secret` | reads or overwrites other files | allow only certain characters |
| calls `subprocess.run(text, shell=True)` | `a.png; rm -rf ~` | runs a second command | a list: `["resize", name]` |
| calls `eval(text)` to read a number | any Python code | runs it | `int(text)`, `json.loads(text)` |
| loads a file with `pickle.load` | a prepared file | runs any code while loading | JSON |

`pickle` surprises most people. It's a module that stores Python objects in a file, and it looks like a more comfortable JSON. But a pickle can contain instructions, and loading it carries them out. Here is a harmless one:

```python
import json
import pickle


class Trick:
    def __reduce__(self):                       # tells pickle how to rebuild the object
        return (print, ("this ran while loading;",))


received = pickle.dumps(Trick())                # what a stranger sends you

pickle.loads(received)                          # it could have deleted your files instead
try:
    json.loads('{"cents": __import__("os")}')
except json.JSONDecodeError:
    print("JSON only knows data")
```

The program prints `this ran while loading;
JSON only knows data`.

So use pickle only for files that your own program has written and nobody else can change.

**Validate at the door.** Check data once, where it comes in, and turn it into a type of your own. In the next lab, one function takes a line and returns a valid request or an error. All the code behind it can rely on that. Say what is *allowed* and refuse the rest. A list of what's forbidden is never complete.

**Drop what you don't need.** Addresses often end in something like `?token=abc` or `?email=ann@x.org`. For a report about slow pages, you don't need that part, so don't store it. What you don't have can't be stolen.

**Secrets** are passwords, keys and tokens:

| Rule | Why |
|---|---|
| Never write them into the code. Read them from the environment: `os.environ["SHOP_TOKEN"]`. | Code is copied, shared and kept in Git forever. |
| Put files that contain them, such as `.env`, into `.gitignore`. | One `git add .` is enough. |
| Never put them into logs, error messages or addresses. | All of these are read by others. |
| Was one published? Make a new one, and switch the old one off. | Deleting the text doesn't help: somebody may have it. |
| Create them with `secrets.token_urlsafe()`, not with `random`. | The numbers from `random` can be predicted. |

> [!WARNING]
> Never invent your own way to store passwords, and never store them readable. Use a finished library for it, such as `argon2-cffi`.

You can't make a program perfectly safe. But most real attacks use one of the few openings in these tables, and you can close them.

## Import a log
id: import_log
difficulty: hard
minutes: 35
concepts: validation, transactions, idempotent import, SQLite

Each line of the log has five parts, separated by spaces: time, method, address, status and duration in milliseconds.

```text
2026-03-01T10:00:00Z GET /cart?user=ann 200 35
2026-03-01T12:00:01+02:00 POST /pay 503 1200
```

The log grows all day, and you import it every hour. The lines you already know must not be counted twice. Write `import_log(conn, source, lines)`, which stores the lines in this table:

```sql
CREATE TABLE requests (
    source TEXT NOT NULL, line INTEGER NOT NULL,          -- where it comes from: file and line number
    at TEXT NOT NULL, method TEXT NOT NULL, path TEXT NOT NULL, status INTEGER NOT NULL, ms INTEGER NOT NULL,
    PRIMARY KEY (source, line)
)
```

`lines` is an iterator of texts. Line numbers count from 1 and include all lines. Return `{"added": a, "known": k, "bad": b}`.

- `at` is stored in UTC, such as `2026-03-01T10:00:01Z`. A time without a zone is bad.
- `path` is the address without `?` and what follows. It must begin with `/`.
- `status` must be from 100 to 599. `ms` is a whole number that isn't negative, with at most 9 digits.
- A line that doesn't fit is **bad**: count it, store nothing, go on. Empty lines are not counted at all.
- If a row for this source and line exists already, it's **known**, and it stays as it is.
- If reading fails in the middle, because `lines` raises an exception, nothing of this call is stored, and the exception goes on.
- The log can be larger than memory.

### Hints
- Split the work: one function for a single line, without a database. How does it report a bad line?
- `datetime.strptime(text, "%Y-%m-%dT%H:%M:%S%z")` understands `Z` and `+02:00`, and it refuses a time without a zone.
- What happens if you insert a row whose key exists already? SQL has a form of `INSERT` that skips it. `rowcount` tells you whether something was added.
- Which one block makes "all or nothing" true for the whole import?

### Starter
```python
def import_log(conn, source, lines):
    counts = {"added": 0, "known": 0, "bad": 0}
    return counts
```

### Solution
```python
from datetime import datetime, timezone


def is_number(text):
    return text.isascii() and text.isdigit() and len(text) <= 9


def parse_line(line):
    """Return (at, method, path, status, ms), or raise a ValueError."""
    at, method, address, status, ms = line.split()          # a ValueError unless there are five
    time = datetime.strptime(at, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    path = address.partition("?")[0]
    if not path.startswith("/"):
        raise ValueError(f"bad path: {path!r}")
    if not is_number(status) or not 100 <= int(status) <= 599:
        raise ValueError(f"bad status: {status!r}")
    if not is_number(ms):
        raise ValueError(f"bad duration: {ms!r}")
    return time.strftime("%Y-%m-%dT%H:%M:%SZ"), method, path, int(status), int(ms)


def import_log(conn, source, lines):
    counts = {"added": 0, "known": 0, "bad": 0}
    with conn:                                  # everything, or nothing
        for number, line in enumerate(lines, 1):
            if line.strip() == "":
                continue
            try:
                row = parse_line(line)
            except (ValueError, OverflowError):
                counts["bad"] += 1
                continue
            added = conn.execute(
                "INSERT OR IGNORE INTO requests VALUES (?, ?, ?, ?, ?, ?, ?)",
                (source, number, *row),
            ).rowcount
            counts["added" if added else "known"] += 1
    return counts
```

### Files
```python file=problem.py
import re
import sqlite3
import tracemalloc
from datetime import datetime, timedelta

from gymkit.spec import Problem

SCHEMA = """CREATE TABLE requests (
    source TEXT NOT NULL, line INTEGER NOT NULL,
    at TEXT NOT NULL, method TEXT NOT NULL, path TEXT NOT NULL, status INTEGER NOT NULL, ms INTEGER NOT NULL,
    PRIMARY KEY (source, line)
)"""
FORM = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(Z|[+-][0-9]{2}:[0-9]{2}) (\S+) (/[^?\s]*)(?:\?\S*)? "
                  r"([1-5][0-9]{2}) ([0-9]{1,9})")


def parsed(line):
    m = FORM.fullmatch(line.strip())
    if not m:
        return None
    try:
        at = datetime.strptime(m[1], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    if m[2] != "Z":
        shift = timedelta(hours=int(m[2][1:3]), minutes=int(m[2][4:]))
        at += -shift if m[2][0] == "+" else shift
    return [at.strftime("%Y-%m-%dT%H:%M:%SZ"), m[3], m[4], int(m[5]), int(m[6])]


def reference(imports, big):
    if big:
        return [[{"added": 15_000, "known": 0, "bad": 0}], "ok"]
    table, out = {}, []
    for source, lines, fails in imports:
        if fails:
            out.append("OSError")
            continue
        counts = {"added": 0, "known": 0, "bad": 0}
        for i, line in enumerate(lines, 1):
            if line.strip():
                row = parsed(line)
                kind = "bad" if row is None else "known" if (source, i) in table else "added"
                counts[kind] += 1
                if kind == "added":
                    table[source, i] = row
        out.append(counts)
    return [out, [[s, i, *row] for (s, i), row in sorted(table.items())]]


def call(module, args):
    imports, big = args
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute(SCHEMA)
        if big:
            lines = (f"2026-03-01T10:00:00Z GET /page/{i} 200 35\n" for i in range(15_000))
            tracemalloc.start()
            try:
                counts = module.import_log(conn, "web.log", lines)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            return [[counts], "ok" if peak < 700_000 else f"used {peak // 1000} KB: are all lines kept in memory?"]
        out = []

        def reading(lines, fails):
            yield from lines
            if fails:
                raise OSError("the disk is gone")

        for source, lines, fails in imports:
            try:
                out.append(module.import_log(conn, source, reading(lines, fails)))
            except OSError:
                out.append("OSError")
        return [out, [list(r) for r in conn.execute("SELECT * FROM requests ORDER BY source, line")]]
    finally:
        conn.close()


def cases():
    a = "2026-03-01T10:00:00Z GET /cart?user=ann 200 35\n"
    b = "2026-03-01T12:00:01+02:00 POST /pay 503 1200"
    bad_time = ["2026-03-01T10:00:00 GET / 200 1", "2026-02-30T10:00:00Z GET / 200 1", "yesterday GET / 200 1", "2026-03-01T10:00:00+05:30 GET / 200 1"]
    bad_rest = ["hello", a.strip() + " more", a.replace("/cart", "cart"), a.replace("200", "99"), a.replace("200", "600"),
                a.replace("200", "20x"), a.replace(" 35", " -1"), a.replace(" 35", " 3.5"), a.replace(" 35", " ²"), a.replace(" 35", " ٣٥"), a.replace(" 35", " 1234567890")]
    rows = [
        ([["web.log", [a, b], False]], "two lines"),
        ([["web.log", [a], False], ["web.log", [a, b], False]], "the log has grown"),
        ([["web.log", [a], False], ["old.log", [a], False]], "two sources"),
        ([["web.log", [a, "", "  \n", "garbage", b], False]], "empty and bad lines have numbers too"),
        ([["web.log", bad_time, False]], "times"),
        ([["web.log", bad_rest, False]], "bad fields"),
        ([["web.log", [a], False], ["web.log", [b, b, a], True], ["web.log", [a, b], False]], "reading fails"),
        ([["web.log", [a], False], ["web.log", [b], False]], "a known row stays as it is"),
        ([["it's.log", ["2026-03-01T10:00:00Z GET /'); DROP TABLE requests;-- 200 1", "2026-03-01T10:00:00Z GET /');-- 200 1"], False]], "strange characters"),
        ([["web.log", ["2026-01-01T00:30:00+01:00 GET /? 200 0"], False]], "over the new year"),
    ]
    return [{"imports": i, "big": False, "_name": n} for i, n in rows] + [{"imports": [], "big": True, "_name": "15,000 lines"}]


def build():
    return Problem(slug="import_log", title="Import a log", difficulty="hard",
                   summary="validation, transactions, idempotent import, SQLite", params=["imports", "big"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
An operation that you can repeat without changing the result is called **idempotent**. The import is, because each row has a key that says where it comes from: source and line number. `INSERT OR IGNORE` skips a key that exists already.

Without such a key, you'd have to remember how far you got last time. After a crash, that note is wrong.

`with conn:` stands around the whole loop. If the log ends in the middle with an error, half an import would be worse than none, since nobody knows which half.

Times are stored in UTC and in one fixed form. Then `at < '2026-03-02'` works as a comparison of texts, also for a server in another time zone.

```python
from datetime import datetime, timezone


def is_number(text):
    return text.isascii() and text.isdigit() and len(text) <= 9


def parse_line(line):
    """Return (at, method, path, status, ms), or raise a ValueError."""
    at, method, address, status, ms = line.split()          # a ValueError unless there are five
    time = datetime.strptime(at, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    path = address.partition("?")[0]
    if not path.startswith("/"):
        raise ValueError(f"bad path: {path!r}")
    if not is_number(status) or not 100 <= int(status) <= 599:
        raise ValueError(f"bad status: {status!r}")
    if not is_number(ms):
        raise ValueError(f"bad duration: {ms!r}")
    return time.strftime("%Y-%m-%dT%H:%M:%SZ"), method, path, int(status), int(ms)


def import_log(conn, source, lines):
    counts = {"added": 0, "known": 0, "bad": 0}
    with conn:                                  # everything, or nothing
        for number, line in enumerate(lines, 1):
            if line.strip() == "":
                continue
            try:
                row = parse_line(line)
            except (ValueError, OverflowError):
                counts["bad"] += 1
                continue
            added = conn.execute(
                "INSERT OR IGNORE INTO requests VALUES (?, ?, ?, ?, ?, ?, ?)",
                (source, number, *row),
            ).rowcount
            counts["added" if added else "known"] += 1
    return counts
```

## Challenge: Find the slow pages
id: slow_pages
difficulty: hard
minutes: 30
concepts: challenge, choose the method, SQL

Now the question from the beginning: which pages are slow, and which ones fail? An average hides the problem. If 95 visitors wait 30 ms and 5 wait 10 seconds, the average looks harmless, and five customers are gone. So people look at the **95th percentile**, or p95: 95 percent of the requests took this long or less.

Write `slow_pages(conn, since, until, limit)` for the table `requests` from the lab before. It returns a list of `(path, requests, errors, p95)`:

- Only requests with `since <= at < until` count.
- `errors` is the number of requests with a status of 500 or more.
- `p95`: sort the `n` durations of a page. Take the one at position `ceil(0.95 * n)`, counting from 1. For 20 requests that's the 19th, for 10 it's the 10th.
- The page with the largest p95 comes first. For equal ones, go by path. Return at most `limit` pages.

Let the database do the work. The table can have many millions of rows, and the tests check that you don't load them all into Python.

### Hints
- Solve it on paper for one page with 20 requests. What do you have to know about each request, besides its duration?
- Which SQL tool gives each row a number inside its group, without collapsing the group? And which one gives each row the size of its group?
- `ceil(0.95 * n)` is the first position `k` with `k * 100 >= n * 95`. How do you pick the smallest duration that fulfils this?
- The counting of errors happens in the same step as the last one. `SUM(status >= 500)` adds up ones and zeros.

### Starter
```python
def slow_pages(conn, since, until, limit):
    pass
```

### Solution
```python
QUERY = """
WITH ranked AS (
    SELECT path, status, ms,
           ROW_NUMBER() OVER (PARTITION BY path ORDER BY ms) AS place,
           COUNT(*)     OVER (PARTITION BY path)             AS total
    FROM requests
    WHERE at >= ? AND at < ?
)
SELECT path, total, SUM(status >= 500) AS errors,
       MIN(CASE WHEN place * 100 >= total * 95 THEN ms END) AS p95
FROM ranked
GROUP BY path
ORDER BY p95 DESC, path
LIMIT ?
"""


def slow_pages(conn, since, until, limit):
    return conn.execute(QUERY, (since, until, limit)).fetchall()
```

### Files
```python file=problem.py
import random
import sqlite3
import tracemalloc

from gymkit.spec import Problem


def rows_of(rows):
    if isinstance(rows, list):
        return rows
    rng = random.Random(rows)
    return [[f"2026-03-{rng.randrange(1, 29):02}T10:00:00Z", f"/p{rng.randrange(40)}", rng.choice([200, 200, 404, 503]), rng.randrange(5000)]
            for _ in range(40_000)]


def reference(rows, since, until, limit):
    pages = {}
    for at, path, status, ms in rows_of(rows):
        if since <= at < until:
            pages.setdefault(path, []).append((ms, status))
    out = []
    for path, seen in pages.items():
        n = len(seen)
        out.append([path, n, sum(s > 499 for _, s in seen), sorted(seen)[(95 * n + 99) // 100 - 1][0]])
    return [sorted(out, key=lambda r: (-r[3], r[0]))[:limit], "ok"]


def call(module, args):
    rows, since, until, limit = args
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE requests (source TEXT, line INTEGER, at TEXT, method TEXT, path TEXT, status INTEGER, ms INTEGER, "
                     "PRIMARY KEY (source, line))")
        conn.executemany("INSERT INTO requests VALUES ('web.log', ?, ?, 'GET', ?, ?, ?)",
                         ([i, *row] for i, row in enumerate(rows_of(rows), 1)))
        conn.commit()
        tracemalloc.start()
        try:
            got = [list(r) for r in module.slow_pages(conn, since, until, limit)]
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        return [got, "ok" if peak < 1_000_000 else "too much was loaded into Python: let the database count"]
    finally:
        conn.close()


def cases():
    def many(path, times, status=200, at="2026-03-01T10:00:00Z"):
        return [[at, path, status, ms] for ms in times]

    everything = ["0000", "9999", 10]
    twenty = list(range(20, 0, -1))
    rows = [
        ([many("/a", twenty) + many("/b", [900], 503), *everything], "two pages"),
        ([many("/a", range(1, 11)) + many("/b", range(1, 22)) + many("/c", range(1, 41)) + many("/d", range(1, 101)), *everything], "positions for 10, 21, 40 and 100"),
        ([many("/slow", [5] * 95 + [10_000] * 5) + many("/slower", [5] * 94 + [10_000] * 6), *everything], "just below and just above"),
        ([many("/b", [7]) + many("/a", [7]) + many("/c", [8]), *everything], "equal times"),
        ([many("/a", [1], 499) + many("/a", [1], 500) + many("/a", [1], 599) + many("/a", [1], 404), *everything], "what counts as an error"),
        ([many("/in", [1], at="2026-03-01T00:00:00Z") + many("/out", [2], at="2026-03-02T00:00:00Z") + many("/in", [3], at="2026-02-28T23:59:59Z"),
          "2026-03-01T00:00:00Z", "2026-03-02T00:00:00Z", 10], "one day"),
        ([many("/a", [1]) + many("/b", [2]) + many("/c", [3]), "0000", "9999", 2], "a limit"),
        ([[], *everything], "no requests"),
        ([many("/zero", [0, 0, 0]), *everything], "a duration of 0"),
        ([5, "2026-03-05", "2026-03-20", 7], "40,000 requests"),
    ]
    return [{"rows": r, "since": s, "until": u, "limit": n, "_name": name} for (r, s, u, n), name in rows]


def build():
    return Problem(slug="slow_pages", title="Challenge: Find the slow pages", difficulty="hard",
                   summary="challenge, choose the method, SQL", params=["rows", "since", "until", "limit"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The query has two steps. The first one gives each request its place among the requests of the same page, and the number of them. That's what window functions are for: they add something to each row and keep all rows. The second step groups them, and takes the smallest duration whose place is far enough.

`place * 100 >= total * 95` stays with whole numbers. 0.95 can't be stored exactly as a `float`, and with whole numbers you don't have to think about whether that matters.

`WHERE at >= ? AND at < ?` includes the first moment and excludes the last, so the days of a month fit together without gaps and without counting anything twice.

```python
QUERY = """
WITH ranked AS (
    SELECT path, status, ms,
           ROW_NUMBER() OVER (PARTITION BY path ORDER BY ms) AS place,
           COUNT(*)     OVER (PARTITION BY path)             AS total
    FROM requests
    WHERE at >= ? AND at < ?
)
SELECT path, total, SUM(status >= 500) AS errors,
       MIN(CASE WHEN place * 100 >= total * 95 THEN ms END) AS p95
FROM ranked
GROUP BY path
ORDER BY p95 DESC, path
LIMIT ?
"""


def slow_pages(conn, since, until, limit):
    return conn.execute(QUERY, (since, until, limit)).fetchall()
```

## Package a program and check it automatically
id: py_packaging
minutes: 13
summary: Describe a project in pyproject.toml, install it as a command, and let tools check style, types and tests.
concepts: pyproject.toml, pip, entry points, ruff, mypy, continuous integration

You want to give the program to a colleague. "Copy the folder, go into it, and type `python -m loglens.cli`" is not what people expect. They want this:

```sh
python -m pip install loglens
loglens report
```

For that, a project describes itself in the file `pyproject.toml`. The format is called TOML and is easy to read: sections in brackets, and `name = value` below them.

| Section | Says | Example |
|---|---|---|
| `[project]` | name, version, oldest Python version | `requires-python = ">=3.11"` |
| `dependencies` | which packages it needs to run | `["httpx>=0.27"]` |
| `[project.optional-dependencies]` | what only developers need | `dev = ["pytest", "ruff", "mypy"]` |
| `[project.scripts]` | which command it adds, and the function behind it | `loglens = "loglens.cli:main"` |
| `[build-system]` | which tool builds the package | `setuptools` |
| `[tool.NAME]` | settings of other tools | `[tool.ruff]` |

`python -m pip install -e ".[dev]"` in the project folder installs the project in the current environment. `-e` means **editable**: what you change in the files takes effect at once. `[dev]` adds the packages for developers.

From version 3.11 on, Python reads TOML with the module `tomllib`. What you get is dicts, lists and texts, as with JSON. This program takes such a description apart:

```python
import json

described = """
{"project": {"name": "loglens", "version": "0.1.0",
             "scripts": {"loglens": "loglens.cli:main"}}}
"""                                             # the same as in pyproject.toml, written as JSON
project = json.loads(described)["project"]
for command, target in project["scripts"].items():
    module, function = target.split(":")
    print(f"{command} calls {function}() from {module}")
```

The program prints `loglens calls main() from loglens.cli`.

**Version numbers** usually have three parts, such as `1.4.2`. Raise the last one for a repair, the middle one for something new, and the first one if programs that use yours have to change.

**Let tools find the simple mistakes.** A review by a person should be about whether the program does the right thing. The rest can be checked by programs:

| Command | Finds | Example |
|---|---|---|
| `ruff format .` | nothing; it rewrites the layout in one common style | nobody has to discuss spaces |
| `ruff check .` | suspicious code | an import that isn't used, a mutable default argument |
| `mypy` | types that don't fit together | a function gets `None` where it expects a `str` |
| `pytest` | wrong results | your tests |

`ruff` can also look for security problems. The setting `"S608"` in the project below warns you about SQL that is built from texts.

**Check every change automatically.** You'll forget to run them all. So let a server do it each time you push to GitHub. This is called **continuous integration**, or CI. The file `.github/workflows/check.yml` describes the steps. A fresh computer gets your code, installs it, and runs the checks, once for each Python version in the list. If one fails, the change gets a red mark, and you see it before anybody uses it.

CI also catches the most common sentence in software: "It works on my computer." If you forgot to commit a file, the fresh computer doesn't have it.

## Build the log analyzer
id: py_log_app
minutes: 30
summary: Assemble the analyzer as an installable package with types, tests and automated checks.
concepts: project, packaging, SQLite, HTTP, CI

You've written the three difficult parts in the labs. In this lesson you turn them into a package that can be installed. This is how the parts depend on each other:

```mermaid
flowchart LR
    C["cli.py<br/>the command line"] --> F["fetch.py<br/>HTTP"]
    C --> S["store.py<br/>SQL"]
    S --> P["parse.py<br/>one line"]
```

Only `fetch.py` knows about HTTP, only `store.py` knows SQL, and `parse.py` knows neither. Each of them can be tested without the others.

Create a folder `loglens-project` with these files. The first line of each block is a comment with the file's name.

```text
# pyproject.toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "loglens"
version = "0.1.0"
description = "Which pages of a website are slow, and which ones fail?"
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = ["pytest", "ruff", "mypy"]

[project.scripts]
loglens = "loglens.cli:main"

[tool.setuptools]
packages = ["loglens"]

[tool.ruff]
line-length = 110

[tool.ruff.lint]
select = ["E", "F", "I", "B", "S608"]

[tool.mypy]
strict = true
packages = ["loglens"]
```

```text
# .gitignore
.venv/
__pycache__/
*.egg-info/
*.db
.env
```

```text
# loglens/__init__.py
"""Reads web server logs into SQLite and reports slow and failing pages."""
```

```text
# loglens/parse.py
"""One log line in, one request out. No files and no database here."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Request:
    at: str                                     # always UTC, such as 2026-03-01T10:00:00Z
    method: str
    path: str
    status: int
    ms: int


def parse_line(line: str) -> Request:
    """'2026-03-01T10:00:00Z GET /cart?id=7 200 35' -> Request. Raises ValueError for anything else."""
    try:
        at, method, target, status, ms = line.split()
    except ValueError:
        raise ValueError("expected five fields") from None
    time = datetime.strptime(at, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    path, _, _ = target.partition("?")          # the part after ? can hold private data
    if not path.startswith("/"):
        raise ValueError(f"bad path: {path!r}")
    if not (status.isascii() and status.isdigit() and 100 <= int(status) <= 599):
        raise ValueError(f"bad status: {status!r}")
    if not (ms.isascii() and ms.isdigit() and len(ms) <= 9):
        raise ValueError(f"bad duration: {ms!r}")
    return Request(time.strftime("%Y-%m-%dT%H:%M:%SZ"), method, path, int(status), int(ms))
```

```text
# loglens/store.py
"""Everything that knows SQL."""

import sqlite3
from collections.abc import Iterable

from loglens.parse import parse_line

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    source TEXT NOT NULL,
    line   INTEGER NOT NULL,
    at     TEXT NOT NULL,
    method TEXT NOT NULL,
    path   TEXT NOT NULL,
    status INTEGER NOT NULL,
    ms     INTEGER NOT NULL,
    PRIMARY KEY (source, line)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS requests_by_time ON requests (at);
"""

REPORT = """
WITH ranked AS (
    SELECT path, status, ms,
           ROW_NUMBER() OVER (PARTITION BY path ORDER BY ms) AS place,
           COUNT(*)     OVER (PARTITION BY path)             AS total
    FROM requests
    WHERE at >= ? AND at < ?
)
SELECT path, total, SUM(status >= 500) AS errors,
       MIN(CASE WHEN place * 100 >= total * 95 THEN ms END) AS p95
FROM ranked
GROUP BY path
ORDER BY p95 DESC, path
LIMIT ?
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def import_lines(conn: sqlite3.Connection, source: str, lines: Iterable[str]) -> dict[str, int]:
    """Store the lines of one source. Importing the same source again adds only what is new."""
    counts = {"added": 0, "known": 0, "bad": 0}
    with conn:
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                r = parse_line(line)
            except ValueError:
                counts["bad"] += 1
                continue
            added = conn.execute(
                "INSERT OR IGNORE INTO requests VALUES (?, ?, ?, ?, ?, ?, ?)",
                (source, number, r.at, r.method, r.path, r.status, r.ms),
            ).rowcount
            counts["added" if added else "known"] += 1
    return counts


Page = tuple[str, int, int, int]                # path, requests, errors, p95 in ms


def slow_pages(conn: sqlite3.Connection, since: str, until: str, limit: int) -> list[Page]:
    """The pages with requests in this time, the slowest first."""
    return conn.execute(REPORT, (since, until, limit)).fetchall()
```

```text
# loglens/fetch.py
"""Download a log over HTTP, with a timeout, a size limit and a few attempts."""

import time
import urllib.error
import urllib.request
from collections.abc import Callable

MAX_BYTES = 50_000_000
RETRY = {429, 500, 502, 503, 504}


class FetchError(Exception):
    pass


class NoRedirects(urllib.request.HTTPRedirectHandler):
    """Refuse to be sent elsewhere: the token would go to the other address too."""

    def redirect_request(self, *args: object) -> None:
        return None


opener = urllib.request.build_opener(NoRedirects)


def download(url: str, token: str | None) -> str:
    request = urllib.request.Request(url)
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with opener.open(request, timeout=10) as response:
        data: bytes = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise FetchError(f"the log is larger than {MAX_BYTES} bytes")
    return data.decode("utf-8", errors="replace")


def fetch(url: str, token: str | None = None, sleep: Callable[[float], None] = time.sleep) -> str:
    if not url.startswith(("https://", "http://localhost:", "http://127.0.0.1:")):
        raise FetchError("only https addresses are allowed")
    reason = ""
    for wait in (1, 2, 4, 0):
        try:
            return download(url, token)
        except urllib.error.HTTPError as e:
            reason = f"status {e.code}"
            if e.code not in RETRY:
                break
        except OSError as e:                    # no connection, or the timeout
            reason = str(e)
        if wait:
            sleep(wait)
    raise FetchError(f"cannot download the log: {reason}")
```

```text
# loglens/cli.py
"""The command line. Installed as the command loglens."""

import argparse
import os
import sqlite3
import sys

from loglens.fetch import FetchError, fetch
from loglens.store import connect, import_lines, slow_pages


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="loglens")
    parser.add_argument("--db", default="loglens.db")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("import", help="read a log file or an https address")
    add.add_argument("source")
    report = commands.add_parser("report", help="show the slowest pages")
    report.add_argument("--since", default="0000")
    report.add_argument("--until", default="9999")
    report.add_argument("--limit", type=int, default=10)
    return parser


def run(args: argparse.Namespace, conn: sqlite3.Connection) -> None:
    if args.command == "import":
        if "://" in args.source:
            text = fetch(args.source, os.environ.get("LOGLENS_TOKEN"))
            counts = import_lines(conn, args.source, text.splitlines())
        else:
            with open(args.source, encoding="utf-8", errors="replace") as f:
                counts = import_lines(conn, os.path.abspath(args.source), f)
        print(", ".join(f"{n} {name}" for name, n in counts.items()))
        return
    print(f"{'p95 ms':>7} {'errors':>7} {'requests':>9}  page")
    for path, requests, errors, p95 in slow_pages(conn, args.since, args.until, args.limit):
        print(f"{p95:>7} {errors:>7} {requests:>9}  {path}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        conn = connect(args.db)
        try:
            run(args, conn)
        finally:
            conn.close()
    except (OSError, FetchError, sqlite3.Error) as e:
        print(f"loglens: {e}", file=sys.stderr)
        return 1
    return 0
```

A few details to notice:

- `errors="replace"` when reading the log: one broken byte shouldn't stop the import of a million lines.
- `WITHOUT ROWID` stores the table sorted by its key. That saves space for tables like this one.
- The class `NoRedirects` keeps `urllib` from following a redirect, because the token would go along.
- The token comes from the environment variable `LOGLENS_TOKEN`, never from the command line. Other users of the same computer can see the command lines of running programs.

The rule from the store, in small: a key that says where a row comes from makes it safe to import twice.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE requests (source TEXT, line INTEGER, path TEXT, PRIMARY KEY (source, line))")
log = ["/cart", "/pay"]
for _ in range(2):                              # the same log, two hours in a row
    for number, path in enumerate(log, 1):
        db.execute("INSERT OR IGNORE INTO requests VALUES (?, ?, ?)", ("web.log", number, path))
print(db.execute("SELECT COUNT(*) FROM requests").fetchone()[0], "rows")
db.close()
```

The program prints `2 rows`.

**The tests.** `test_fetch.py` starts a real web server on your own computer, on a free port. It answers with whatever the test has prepared:

```text
# tests/test_parse.py
import pytest

from loglens.parse import Request, parse_line


def test_a_normal_line():
    assert parse_line("2026-03-01T10:00:00Z GET /cart 200 35\n") == Request(
        "2026-03-01T10:00:00Z", "GET", "/cart", 200, 35)


def test_times_become_utc_and_private_data_is_dropped():
    r = parse_line("2026-03-01T01:30:00+02:00 GET /reset?token=abc 200 35")
    assert (r.at, r.path) == ("2026-02-28T23:30:00Z", "/reset")


@pytest.mark.parametrize("line", [
    "", "hello", "2026-03-01 GET / 200 35", "2026-03-01T10:00:00 GET / 200 35",
    "2026-03-01T10:00:00Z GET cart 200 35", "2026-03-01T10:00:00Z GET / 999 35",
    "2026-03-01T10:00:00Z GET / 200 -1",
])
def test_bad_lines(line):
    with pytest.raises(ValueError):
        parse_line(line)
```

```text
# tests/test_store.py
import pytest

from loglens.store import connect, import_lines, slow_pages


@pytest.fixture
def conn():
    connection = connect(":memory:")
    yield connection
    connection.close()


def line(second, path, status, ms):
    return f"2026-03-01T10:00:{second:02}Z GET {path} {status} {ms}"


def test_importing_twice_adds_only_new_lines(conn):
    log = [line(1, "/a", 200, 5), "garbage", line(2, "/a", 200, 5)]
    assert import_lines(conn, "web.log", log) == {"added": 2, "known": 0, "bad": 1}
    log.append(line(3, "/a", 200, 5))
    assert import_lines(conn, "web.log", log) == {"added": 1, "known": 2, "bad": 1}


def test_if_reading_fails_nothing_is_stored(conn):
    def broken():
        yield line(1, "/a", 200, 5)
        raise OSError("disk gone")

    with pytest.raises(OSError):
        import_lines(conn, "web.log", broken())
    assert slow_pages(conn, "0000", "9999", 10) == []


def test_slow_pages(conn):
    log = [line(i, "/a", 200, i) for i in range(1, 21)]
    log += [line(30, "/b", 503, 900), line(59, "/late", 200, 9999)]
    import_lines(conn, "web.log", log)
    until = "2026-03-01T10:00:59Z"
    assert slow_pages(conn, "0000", until, 10) == [("/b", 1, 1, 900), ("/a", 20, 0, 19)]
    assert slow_pages(conn, "0000", until, 1) == [("/b", 1, 1, 900)]
```

```text
# tests/test_fetch.py
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from loglens.fetch import FetchError, fetch


@pytest.fixture
def server():
    """A real web server on this computer. It answers with the given list of (status, text)."""
    answers, seen = [], []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("Authorization"))
            status, text = answers.pop(0)
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "/elsewhere")
            self.end_headers()
            self.wfile.write(text.encode())

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)       # port 0: take any free one
    thread = threading.Thread(target=httpd.serve_forever)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}/log", answers, seen
    httpd.shutdown()
    thread.join()
    httpd.server_close()


def test_it_tries_again_after_a_temporary_error(server):
    url, answers, seen = server
    answers += [(503, ""), (429, ""), (200, "hello")]
    waits = []
    assert fetch(url, "s3cret", waits.append) == "hello"
    assert waits == [1, 2]
    assert seen == ["Bearer s3cret"] * 3


def test_it_gives_up_at_once_if_the_page_is_missing(server):
    url, answers, seen = server
    answers += [(404, "")]
    with pytest.raises(FetchError, match="404") as e:
        fetch(url, "s3cret", pytest.fail)
    assert "s3cret" not in str(e.value)


def test_it_does_not_follow_a_redirect(server):
    url, answers, seen = server
    answers += [(302, ""), (200, "stolen")]
    with pytest.raises(FetchError, match="302"):
        fetch(url, "s3cret", pytest.fail)
    assert len(seen) == 1


def test_only_https():
    with pytest.raises(FetchError, match="https"):
        fetch("http://example.org/log")
```

```text
# tests/test_cli.py
from loglens.cli import main

LOG = """\
2026-03-01T10:00:00Z GET /cart 200 35
2026-03-01T10:00:01Z GET /pay 500 1200
"""


def test_import_and_report(tmp_path, capsys):
    db, log = str(tmp_path / "x.db"), tmp_path / "web.log"
    log.write_text(LOG, encoding="utf-8")
    assert main(["--db", db, "import", str(log)]) == 0
    assert main(["--db", db, "report"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "2 added, 0 known, 0 bad",
        " p95 ms  errors  requests  page",
        "   1200       1         1  /pay",
        "     35       0         1  /cart",
    ]


def test_a_missing_file(tmp_path, capsys):
    assert main(["--db", str(tmp_path / "x.db"), "import", "nope.log"]) == 1
    assert capsys.readouterr().err.startswith("loglens: ")
```

**The automated check** for GitHub:

```text
# .github/workflows/check.yml
name: check
on: [push, pull_request]

jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.15"]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: ${{ matrix.python-version }}
      - run: python -m pip install -e ".[dev]"
      - run: ruff check .
      - run: mypy
      - run: pytest
```

Now install it and run all checks:

```sh
git init -b main
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
mypy
pytest
```

You should see `All checks passed!`, `Success: no issues found` and `18 passed`. Then try the command. Save a few lines like those in the lab as `web.log`:

```sh
loglens import web.log
loglens import web.log
loglens report
```

The second import should say `0 added`.

**Make it yours:**

| Idea | What you practice |
|---|---|
| `report --json` for other programs | a second output format |
| a log that starts again each night under the same name | what identifies a source? |
| compare two weeks and show what got slower | a harder query |
| read compressed files that end in `.gz` | the module `gzip` |
| warn if more than 1 percent of the requests fail | exit codes that other programs use |

The second idea is a real problem. If `web.log` is emptied each night, line 1 of today looks like line 1 of yesterday, and it's skipped as "known". Think about what else could be part of the key before you read how other tools solve it.

# 16 · Concurrency
Professional: Do many things at overlapping times: threads, processes and `asyncio`, and when each one helps.

## Waiting and computing
id: py_concurrency
minutes: 13
summary: Why threads speed up waiting but not computing, and how to hand work to them through a queue.
concepts: threads, GIL, blocking, queue.Queue, workers

> [!NOTE]
> After this chapter you can:
> - choose between threads, processes and coroutines
> - do many slow things at once, with a limit (labs *Build a thread worker pool* and *Run jobs with a concurrency limit*)
> - set time limits and clean up afterwards (lab *Challenge: Prices before the deadline*)
> - find and repair a race (lab *Repair: More tickets than seats*)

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

> [!NOTE]
> Python 3.13 brought a second build without the GIL, called **free-threaded**, and since 3.14 it's officially supported. In it, threads that compute really run at the same time. You have to choose it when you install Python, and a package that isn't ready for it switches the GIL back on. `sys._is_gil_enabled()`, from 3.13 on, tells you what you have. Your code needs locks in both. The next lesson shows why.

Starting a thread per job would be simple, but with 10 000 jobs that's 10 000 connections at once. Instead, start a fixed number of **workers** and give them a queue. Each worker takes a job, does it, and takes the next one. How much time that saves is easy to calculate:

```python
import heapq


def finished_after(durations, workers):
    """Seconds until all downloads are done, if each worker takes the next one when it's free."""
    free_at = [0] * workers                     # when each worker is free again
    for seconds in durations:
        start = heapq.heappop(free_at)          # the first one that is free
        heapq.heappush(free_at, start + seconds)
    return max(free_at)


downloads = [1] * 20                            # 20 pages, one second each
assert finished_after([10] + [1] * 10, 2) == 10   # the slow page keeps only one worker busy
print([finished_after(downloads, workers) for workers in (1, 4, 20)])
```

The program prints `[20, 5, 1]`: seconds with 1, 4 and 20 workers. Try other numbers. With one page of 10 seconds, no number of workers gets you below 10.

**With real threads** the workers wait at a queue. A browser page can't start threads, so run this one on your computer. Save it as `workers.py` and type `python3 workers.py` in the terminal (`py workers.py` on Windows):

```text
# workers.py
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

It prints `20 jobs`. It takes about 0.05 seconds. One job after the other would take 0.2.

`queue.Queue` is made for this. `get` waits if the queue is empty, and each item goes to exactly one worker. The threads never touch a common variable directly, so nothing can get mixed up.

Results arrive in the order in which jobs **finish**, not in which they started. If you need the original order, send the position along with each job and put the result into the right slot.

An exception in a worker ends that worker and nobody else notices. The program then waits for a result that never comes. Catch it in the worker, store it as the result, and let the main program decide.

## Races and locks
id: py_locks
minutes: 10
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

You can play this through in slow motion. Here a generator stands for a thread: it stops at each `yield`, and you decide who is next. `play("ABAB")` lets A and B take turns:

```python
from itertools import permutations

shared = {"n": 5}


def add_one():
    value = shared["n"]                         # read
    yield                                       # here the other thread can get its turn
    shared["n"] = value + 1                     # write, based on what was read
    yield


def play(turns):
    shared["n"] = 5
    threads = {"A": add_one(), "B": add_one()}
    for name in turns:
        next(threads[name])                     # this thread does its next step
    return shared["n"]


assert play("AABB") == 7                        # one after the other: right
assert play("ABAB") == 6                        # both read 5: one addition is lost
orders = sorted(set(permutations("AABB")))
right = ["".join(turns) for turns in orders if play(turns) == 7]
print(len(orders), "orders, right:", right)
```

The program prints `6 orders, right: ['AABB', 'BBAA']`.

Four of the six orders lose an addition. The two right ones are those in which nobody comes between reading and writing. In a real program, the time between the two is tiny, so the wrong orders are rare, and that makes them so hard to find.

A **lock** allows only the right orders. Only one thread can hold it. Whoever comes second waits at the `with` line until the first has left the block.

This program has real threads and makes the race happen every time, by waiting between reading and writing. Save it as `counter.py` and type `python3 counter.py` in the terminal (`py counter.py` on Windows):

```text
# counter.py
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

It prints `10`.

A lock works only if **everybody** uses it. One place that changes the value without the lock is enough to break it. So keep the lock next to the data it protects, in the same class, and change the data only in that class's methods.

A lock is one of several tools for threads. Pick by what you want to say:

| You want | Use |
|---|---|
| only one thread at a time in this block | `threading.Lock()` |
| the same, but the holder may enter again | `threading.RLock()` |
| at most `n` threads at a time | `threading.Semaphore(n)` |
| threads to wait until something has happened | `threading.Event()` |
| to hand values from one thread to another | `queue.Queue()` |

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
- The first lesson of this chapter shows how jobs travel from one thread to others. What has to travel here, besides the job itself, so that its result finds the right place?
- How does a worker learn that there's nothing left to do? How many such messages do you need for three workers?
- What happens to a thread if its job raises? What has to happen instead?
- When may `run_pool` return? Which method waits for the end of a thread?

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
minutes: 11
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
from concurrent.futures import Executor, Future, as_completed


class OneAtATime(Executor):
    """A pool without threads: it does each job at once. Useful for tests, too."""

    def submit(self, fn, *args):
        future = Future()
        try:
            future.set_result(fn(*args))
        except Exception as e:
            future.set_exception(e)             # kept, until somebody asks for the result
        return future


def lookup(n):
    if n == 3:
        raise KeyError(n)
    return n * n


def collect(pool):
    ok, failed = {}, []
    futures = {pool.submit(lookup, n): n for n in range(5)}   # future -> its input
    for f in as_completed(futures):             # in the order in which they finish
        n = futures[f]
        try:
            ok[n] = f.result()                  # raises what the job raised
        except KeyError:
            failed.append(n)
    return sorted(ok.items()), failed


print(*collect(OneAtATime()))
```

The program prints `[(0, 0), (1, 1), (2, 4), (4, 16)] [3]`.

This pool has no threads, so it runs on this page, and it shows what a future is: a box that holds a result or an exception. `collect` doesn't care which pool it gets. With `ThreadPoolExecutor(max_workers=4)`, the same function does the lookups at the same time.

The next program does that, and calculates with two processes as well. Save it as `pools.py` and type `python3 pools.py` in the terminal (`py pools.py` on Windows):

```text
# pools.py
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

It prints `[(0, 0), (1, 1), (2, 4), (4, 16)] [3]`.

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

| You write | What happens |
|---|---|
| `boil("tea", 1)` | nothing runs; you get a coroutine |
| `await boil("tea", 1)` | it runs, and you go on when it has finished |
| `asyncio.create_task(boil("tea", 1))` | it's scheduled, and you go on at once |
| `await asyncio.gather(a, b)` | both run overlapping; you get a list of results |
| `await asyncio.sleep(1)` | you pause, others run |
| `await asyncio.to_thread(fn, x)` | an ordinary blocking function runs in a thread |
| `asyncio.run(main())` | starts the event loop; once per program |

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
- `gather` starts everything at once and keeps the order. What is missing, compared with the task?
- Which tool from the lesson is like a room with a fixed number of keys?
- Wrap each job in a small coroutine of your own. What does it have to do before and after the job?
- Is the job really started only when a key is free? Look at where you call `job()`.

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
- What is an item in the queue here, and which new items does it lead to?
- Two pages link to the same third one, at nearly the same time. When must you note that a page is taken: when it is queued, or when it is fetched?
- An empty queue doesn't mean that you're finished. Which counter tells you that every page is done?
- If your crawl hangs at the end, look at the path through your worker for a page that doesn't exist.
- What are the workers doing when all pages are done? How do they end before `crawl` returns?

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

## Async streams
id: py_async_iter
minutes: 10
summary: Hand out values one at a time while waiting for more, with async for and async generators.
concepts: async for, async generators, aclosing, streaming

A chat server sends you messages, one every few seconds, for hours. You want to show each one when it arrives. A coroutine can't do that, because it returns **once**:

```text
messages = await read_messages(chat)      # returns after hours, with everything at once
for message in messages:
    show(message)
```

You met the same problem in chapter 8. There a generator handed out lines one by one, instead of a full list. But an ordinary generator can't use `await`, so while it waits for the next message, the whole event loop would stand still.

You need both: `yield` to hand out a value, and `await` to let others work while you wait. A function with `async def` **and** `yield` is an **async generator**, and `async for` reads from it:

```pycon
>>> import asyncio
>>> async def messages():
...     for text in ["hi", "are you there?"]:
...         await asyncio.sleep(0.01)      # stands for waiting on the network
...         yield text
>>> async def main():
...     async for text in messages():
...         print("got", text)
>>> asyncio.run(main())
got hi
got are you there?
```

Everything you know about loops has an async partner:

| Ordinary | Async | Difference |
|---|---|---|
| `def` with `yield` | `async def` with `yield` | may use `await` between two values |
| `for x in xs` | `async for x in xs` | others can run while the next value is on its way |
| `[f(x) for x in xs]` | `[f(x) async for x in xs]` | collects a whole stream into a list |
| `next(it)` | `await anext(it)` | one value |
| `with` | `async with` | entering and leaving may wait |

`async for` does **not** process several items at once. It's an ordinary loop, one item after the other. What runs in the meantime are your *other* tasks.

**Leaving early.** You often stop before the stream ends. The generator may hold a connection, and its `finally` has to close it. After a `break`, the generator is paused in the middle, and Python cleans it up at some later moment. If you want it closed *now*, wrap it in `contextlib.aclosing`:

```python
import asyncio
from contextlib import aclosing


async def readings(log):
    log.append("open")
    try:
        for value in [18, 19, 42, 20]:
            await asyncio.sleep(0.001)          # waiting for the sensor
            yield value
    finally:
        log.append("close")                     # runs at the end, or when we're closed


async def first_above(limit, log):
    async with aclosing(readings(log)) as stream:
        async for value in stream:
            if value > limit:
                return value                    # leaves the loop and the async with
    return None


async def main():
    log = []
    assert await first_above(40, log) == 42
    assert log == ["open", "close"]             # closed before first_above returned
    assert await first_above(99, log) is None

    doubled = [value * 2 async for value in readings(log)]
    print(doubled, log.count("open"), log.count("close"))


asyncio.run(main())
```

The program prints `[36, 38, 84, 40] 3 3`.

When a generator is closed, its `yield` raises a special exception, `GeneratorExit`, right where it was paused. That's why the `finally` runs. So put everything that must be cleaned up into a `try` **around** the `yield`, including tasks that the generator has started.

A stream also slows the producer down by itself. The code after `yield` runs only when the reader asks for the next value. That's good for memory, but it can waste time: while the reader works on one value, nobody fetches the next. The next lab fixes that.

## Read a paged API as a stream
id: stream_pages
difficulty: hard
minutes: 30
concepts: async generators, tasks, prefetching, cleanup

An API returns a long list of orders in pages. Each page takes a while to arrive, and your program also needs some time for each order. If you load a page only when it's needed, the two waiting times add up. So load the next page in the background, while the current one is being processed.

Write the async generator `stream(fetch_page)`, which yields the items of all pages, one at a time and in order.

- `await fetch_page(token)` returns a pair `(items, next_token)`. Call it with `None` for the first page, and then with the `next_token` of the page before.
- A `next_token` of `None` means that this was the last page. Any other value is a real token, even `0` or `""`.
- `items` may be empty, also in the middle.
- When a page has arrived, start loading the next one **before** you yield its first item. Never be more than one page ahead.
- If loading a page fails, let the exception through, but only after all items of the pages before it were yielded.
- If the reader closes the stream early, cancel the page that is still loading, and wait until it has really stopped.

```text
reader            order 1   order 2   order 3   order 4
page 1   ▒▒▒▒▒▒▒▒
page 2           ▒▒▒▒▒▒▒▒                                  loads while orders 1 and 2 are processed
page 3                                ▒▒▒▒▒▒▒▒
```

The grader notes which pages have been requested at each item, and what is still loading when the stream has been closed.

### Hints
- What starts a coroutine in the background and lets you wait for its result later? You need one variable for it.
- Write down what happens for two pages, in order: wait, start, hand out. In which order does the reader never have to wait longer than necessary?
- What does that variable hold when there is no further page? Which value of the token tells you?
- If the reader leaves, your generator is paused at a `yield`. Which kind of block still runs then? What has to end there, and how do you know that it has?

### Starter
```python
import asyncio


async def stream(fetch_page):
    items, next_token = await fetch_page(None)
    for item in items:
        yield item
```

### Solution
```python
import asyncio


async def stream(fetch_page):
    task = asyncio.create_task(fetch_page(None))
    try:
        while task is not None:
            items, token = await task
            task = None if token is None else asyncio.create_task(fetch_page(token))
            for item in items:
                yield item
    finally:
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
```

### Files
```python file=problem.py
import asyncio
from contextlib import aclosing

from gymkit.spec import Problem

SLOW = 0.5


def reference(pages, tokens, take, broken):
    out = []
    for i, items in enumerate(pages):
        if i == broken:
            return {"items": out, "error": "ConnectionError", "cancelled": [], "still loading": []}
        for item in items:
            requested = min(i + 2, len(pages))
            out.append([item, requested])
            if len(out) == take:
                ahead = [i + 1] if i + 1 < len(pages) else []
                return {"items": out, "error": None, "cancelled": ahead, "still loading": []}
    return {"items": out, "error": None, "cancelled": [], "still loading": []}


def call(module, args):
    pages, tokens, take, broken = args
    requested, loading, cancelled = [], set(), []

    async def fetch_page(token):
        i = 0 if token is None else tokens.index(token) + 1
        requested.append(i)
        loading.add(i)
        try:
            # With `take`, only the pages the reader needs arrive soon; the one after them is slow.
            await asyncio.sleep(SLOW if take and sum(map(len, pages[:i])) >= take else 0.001)
        except asyncio.CancelledError:
            await asyncio.sleep(0.005)          # closing the connection takes a moment
            cancelled.append(i)
            raise
        finally:
            loading.discard(i)
        if i == broken:
            raise ConnectionError(f"page {i}")
        return list(pages[i]), tokens[i] if i < len(tokens) else None

    async def main():
        out, error = [], None
        try:
            async with aclosing(module.stream(fetch_page)) as items:
                async for item in items:
                    await asyncio.sleep(0.004)  # the reader works on the item
                    out.append([item, len(requested)])
                    if len(out) == take or len(out) > 100:
                        break
        except ConnectionError as e:
            error = type(e).__name__
        return {"items": out, "error": error, "cancelled": list(cancelled), "still loading": sorted(loading)}

    return asyncio.run(asyncio.wait_for(main(), 5))


def cases():
    rows = [
        ([["a", "b"], ["c"], ["d", "e"]], ["p2", "p3"], None, None, "three pages"),
        ([["a"]], [], None, None, "one page"),
        ([[]], [], None, None, "nothing at all"),
        ([["a"], [], [], ["b"]], ["x", "y", "z"], None, None, "empty pages in the middle"),
        ([["a"], ["b"], ["c"]], [0, ""], None, None, "tokens 0 and empty text"),
        ([["a", "b", "c"], ["d"], ["e"]], ["p2", "p3"], 2, None, "reader stops on the first page"),
        ([["a"], ["b", "c"], ["d"]], ["p2", "p3"], 2, None, "reader stops on the second page"),
        ([["a"], ["b", "c"]], ["p2"], 2, None, "reader stops on the last page"),
        ([["a", "b"], ["c"], ["d"]], ["p2", "p3"], None, 1, "second page fails"),
        ([["a"], ["b"]], ["p2"], None, 0, "first page fails"),
        ([[None, 0], [False]], ["p2"], None, None, "falsy items"),
    ]
    return [{"pages": p, "tokens": t, "take": n, "broken": b, "_name": name} for p, t, n, b, name in rows]


def build():
    return Problem(slug="stream_pages", title="Read a paged API as a stream", difficulty="hard",
                   summary="async generators, tasks, prefetching, cleanup",
                   params=["pages", "tokens", "take", "broken"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
One variable holds the whole state: the page that is loading, or `None` after the last one. The order of the lines inside the loop does the rest. First wait for the page, then start the next, then yield. If you start the next task after the `for` loop, the result is the same, but nothing overlaps.

The generator is suspended at `yield` while the reader works, and the background task goes on without it. It can't get further ahead than one page, because the next task is started only when the generator runs again.

A failed page needs no code of its own. The exception stays in the task until `await task` raises it, and by then all items of the page before have been handed out.

The `finally` covers three endings: the normal one, where `task` is `None`; a failed page, where the task has already ended and `cancel()` does nothing; and a reader who left, where the task is still loading. `cancel()` is only a request, so the `gather` waits for its effect.

`if token` instead of `if token is None` would stop at a token of `0` or `""`. Only `None` means "no more pages".

```python
import asyncio


async def stream(fetch_page):
    task = asyncio.create_task(fetch_page(None))
    try:
        while task is not None:
            items, token = await task
            task = None if token is None else asyncio.create_task(fetch_page(token))
            for item in items:
                yield item
    finally:
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
```

## Timeouts and cancellation
id: py_cancel
minutes: 12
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

| You want | Use | When time is up |
|---|---|---|
| one job, with a limit | `asyncio.wait_for(job, timeout=2)` | cancels the job, raises `TimeoutError` |
| the first of several | `await asyncio.wait(tasks, ...)`, as below | with `timeout=2`: returns, cancels nothing |
| all of them | `await asyncio.gather(...)` | has no limit of its own |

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

If you wait in several rounds, be careful with the time. A fresh timeout of one second per round adds up. Calculate the **deadline** once, and pass what's left in each round:

```text
loop = asyncio.get_running_loop()               # loop.time() is the clock of the event loop, in seconds
deadline = loop.time() + limit
...
done, pending = await asyncio.wait(pending, timeout=deadline - loop.time(), return_when=...)
```

`except Exception` doesn't catch a `CancelledError`, on purpose. Like `KeyboardInterrupt`, it's only a `BaseException`: a task that should stop must not be kept alive by general error handling. If you catch it to clean up, raise it again.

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
- The lesson's program waits for the first task that is *finished*. What do you have to ask such a task, before you call it a winner?
- After a failure, you wait again. How much time is left in the second round? Calculate one moment in the beginning, and measure against it.
- Which three situations end the loop?
- `cancel()` is only a request. What did the lesson do to wait for its effect?
- What if a replica answers with `0`?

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
- What do you have to remember for each key, while its call is running?
- The first caller starts the work, and all the others only wait. What do they wait for, so that everyone gets the same result or the same exception?
- One of the callers is cancelled. What does Python pass on to the thing they're waiting for, and what did the lesson put in between?
- Who removes the entry when the call has ended? Remember that every caller may be gone by then.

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
- Every caller waits for an answer of its own. What did the people at the doorbell wait for? What do you have to store together with it?
- Two events can send a batch. Which ones? Write one method that both of them use.
- What happens to the timer, if the batch is sent because it's full? Whom would it hit otherwise?
- New items arrive while a batch is being calculated. Which list do they go to, and when do you create it?
- If `run_batch` raises, who has to hear about it? A future can be filled with an exception, too. What if one of the callers has left?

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

## Challenge: Prices before the deadline
id: price_search
difficulty: hard
minutes: 25
concepts: challenge, choose the method

A travel site asks many airlines for a price. Some answer at once, some take a minute, and some fail. The visitor waits two seconds and no longer.

Write `async def price_search(sources, seconds)`. `sources` is a dict from a name to an async function without arguments. Start all of them at the same time, and return a dict with an entry for each name, in the order of `sources`:

| What happened | Entry |
|---|---|
| it returned a value in time | `("ok", value)` |
| it raised an `Exception` in time | `("failed", name of the exception's class)` |
| it didn't finish in time | `("late", None)` |

- Return as soon as all have finished, or after `seconds`.
- Late ones are cancelled, and when your function returns, **none of them is still running**. They may need a moment to clean up.
- If your function itself is cancelled, all of the calls are cancelled too, and none is still running afterwards.
- No sources give an empty dict.

It has to work on Python 3.10, so `asyncio.timeout` and `TaskGroup` are not available.

### Hints
- You want to wait for a group, but only up to a limit, and to know which ones are done. `asyncio.wait` has a `timeout`. What does it return, and what does it not do with the late ones?
- `task.cancel()` is only a request. What do you have to do, so that the task has really ended?
- Which part has to run in any case, whether you reach the end or somebody cancels you?
- `task.exception()` tells you what a finished task raised.

### Starter
```python
import asyncio


async def price_search(sources, seconds):
    pass
```

### Solution
```python
import asyncio


async def price_search(sources, seconds):
    tasks = {name: asyncio.create_task(source()) for name, source in sources.items()}
    if not tasks:
        return {}
    try:
        in_time, _ = await asyncio.wait(tasks.values(), timeout=seconds)
    finally:
        for task in tasks.values():
            task.cancel()                       # does nothing to a finished task
        await asyncio.gather(*tasks.values(), return_exceptions=True)
    result = {}
    for name, task in tasks.items():
        if task not in in_time or task.cancelled():
            result[name] = ("late", None)
        elif task.exception() is not None:
            result[name] = ("failed", type(task.exception()).__name__)
        else:
            result[name] = ("ok", task.result())
    return result
```

### Files
```python file=problem.py
import asyncio
import time

from gymkit.spec import Problem

ERRORS = {"ValueError": ValueError, "ConnectionError": ConnectionError}


def reference(sources, seconds, cancel_after):
    if cancel_after is not None:
        return ["cancelled", len(sources), 0, "ok"]
    out = []
    for name, delay, value in sources:
        entry = ["late", None] if delay > seconds else ["failed", value] if value in ERRORS else ["ok", value]
        out.append([name, entry])
    return [out, len(sources), 0, "ok"]


def call(module, args):
    sources, seconds, cancel_after = args
    started, running = 0, 0

    def make(delay, value):
        async def source():
            nonlocal started, running
            started += 1
            running += 1
            try:
                await asyncio.sleep(delay)
                if value in ERRORS:
                    raise ERRORS[value]("no")
                return value
            finally:
                await asyncio.sleep(0.01)       # cleaning up takes a moment
                running -= 1
        return source

    async def main():
        search = asyncio.ensure_future(module.price_search({n: make(d, v) for n, d, v in sources}, seconds))
        begin = time.monotonic()
        if cancel_after is not None:
            await asyncio.sleep(cancel_after)
            search.cancel()
        try:
            got = [[name, list(entry)] for name, entry in (await search).items()]
        except asyncio.CancelledError:
            got = "cancelled"
        still = running
        took = time.monotonic() - begin
        longest = max([d for _, d, _ in sources], default=0)
        limit = min(longest, seconds) + 0.35
        return [got, started, still, "ok" if took < limit else f"took {took:.2f} s, {limit:.2f} s are allowed"]

    return asyncio.run(main())


def cases():
    rows = [
        ([["a", 0.02, 10], ["b", 0.01, 20]], 5, None, "all in time"),
        ([["a", 0.05, 10], ["b", 30, 20], ["c", 0.0, 30]], 0.2, None, "one is late"),
        ([["a", 0.01, "ValueError"], ["b", 0.03, 7], ["c", 0.0, "ConnectionError"]], 5, None, "failures"),
        ([["a", 30, 1], ["b", 30, "ValueError"]], 0.05, None, "all are late"),
        ([["a", 0.0, None], ["b", 0.0, 0]], 5, None, "None and 0 are values"),
        ([[f"s{i}", 0.1, i] for i in range(20)], 5, None, "at the same time"),
        ([["a", 30, 1], ["b", 30, 2]], 60, 0.05, "the search is cancelled"),
        ([], 1, None, "no sources"),
    ]
    return [{"sources": s, "seconds": t, "cancel_after": c, "_name": n} for s, t, c, n in rows]


def build():
    return Problem(slug="price_search", title="Challenge: Prices before the deadline", difficulty="hard",
                   summary="challenge, choose the method", params=["sources", "seconds", "cancel_after"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
`asyncio.wait` waits for a group with a limit. After the limit, it returns two sets and leaves the late tasks **running**. Cancelling them is your job.

`cancel()` only asks. A task may still have to close a connection. `gather(..., return_exceptions=True)` waits until all have really ended, and it doesn't raise the exceptions, since you look at them yourself afterwards.

The cleanup stands in `finally`, so it also runs if somebody cancels the search. Without it, the visitor closes the page and your server goes on asking all the airlines.

`gather` with `wait_for` around it looks shorter. But when the time is up, `wait_for` cancels everything, and the prices that had already arrived are lost.

```python
import asyncio


async def price_search(sources, seconds):
    tasks = {name: asyncio.create_task(source()) for name, source in sources.items()}
    if not tasks:
        return {}
    try:
        in_time, _ = await asyncio.wait(tasks.values(), timeout=seconds)
    finally:
        for task in tasks.values():
            task.cancel()                       # does nothing to a finished task
        await asyncio.gather(*tasks.values(), return_exceptions=True)
    result = {}
    for name, task in tasks.items():
        if task not in in_time or task.cancelled():
            result[name] = ("late", None)
        elif task.exception() is not None:
            result[name] = ("failed", type(task.exception()).__name__)
        else:
            result[name] = ("ok", task.result())
    return result
```

## Repair: More tickets than seats
id: repair_ticket_shop
difficulty: hard
minutes: 25
concepts: existing code, debugging, concurrency

A concert has 100 seats, and the shop sold 104 tickets. In every test by hand, all was well. It went wrong when many people bought at the same time.

`class TicketShop` should do this:

| Call | Effect |
|---|---|
| `TicketShop(seats, pay)` | `pay(customer)` is an async function that takes a while. It returns `True` if the payment worked, and `False` if not. It can also raise an exception. |
| `await buy(customer)` | returns `True` and adds the customer to `sold`, or returns `False` if no seat is free or the payment didn't work |
| `sold` | the list of the customers with a ticket |
| `left` | the number of free seats |

- There are never more tickets than seats. Nobody has to pay when no seat is free.
- If a payment doesn't work, raises an exception or is cancelled, the seat is free again. An exception goes on to the caller.
- Several customers can pay **at the same time**. A customer who comes while all seats are taken by others who are still paying gets `False`.

Find out how two customers can get the last seat, and repair it.

### Hints
- Async code runs in one thread. At which places can another customer get a turn?
- Write down what happens, step by step, if one seat is left and two customers come. What does each of them see in `left`?
- A lock around everything makes it correct, but then all customers pay one after the other. When must a seat be taken, so that no lock is needed?
- If you take the seat first, when do you have to give it back? Think of all the ways out of `await self.pay(customer)`.

### Starter
```python
class TicketShop:
    def __init__(self, seats, pay):
        self.left = seats
        self.pay = pay
        self.sold = []

    async def buy(self, customer):
        if self.left == 0:
            return False
        paid = await self.pay(customer)
        if not paid:
            return False
        self.left -= 1
        self.sold.append(customer)
        return True
```

### Solution
```python
class TicketShop:
    def __init__(self, seats, pay):
        self.left = seats
        self.pay = pay
        self.sold = []

    async def buy(self, customer):
        if self.left == 0:
            return False
        self.left -= 1                          # reserve before the first await
        paid = False
        try:
            paid = await self.pay(customer)
        finally:
            if not paid:
                self.left += 1                  # not paid, failed or cancelled
        if paid:
            self.sold.append(customer)
        return paid
```

### Files
```python file=problem.py
import asyncio

from gymkit.spec import Problem


def reference(seats, customers):
    """customers: [name, arrives at step, step at which paying ends, outcome]. One step is one round of a fake clock."""
    left, sold, results, asked = seats, [], {}, []
    events = [(at, 1, i) for i, (_, at, _, _) in enumerate(customers)] + [(done, 0, i) for i, (_, _, done, _) in enumerate(customers)]
    inside = set()
    for _, arrives, i in sorted(events):
        name, _, _, outcome = customers[i]
        if arrives:
            if left == 0:
                results[name] = False
            else:
                left -= 1
                inside.add(i)
                asked.append(name)
        elif i in inside:
            if outcome == "ok":
                sold.append(name)
                results[name] = True
            else:
                left += 1
                results[name] = {"no": False}.get(outcome, outcome)
    return [[results[n] for n, *_ in customers], sold, left, asked]


def call(module, args):
    seats, customers = args
    asked = []

    async def main():
        payments = {name: asyncio.get_running_loop().create_future() for name, *_ in customers}

        async def pay(name):
            asked.append(name)
            return await payments[name]

        shop = module.TicketShop(seats, pay)
        tasks = {}
        for step in range(max(done for _, _, done, _ in customers) + 1):
            for name, at, done, outcome in customers:
                if done == step and name in tasks and not tasks[name].done():
                    if outcome == "cancelled":
                        tasks[name].cancel()
                    elif outcome == "ConnectionError":
                        payments[name].set_exception(ConnectionError(name))
                    else:
                        payments[name].set_result(outcome == "ok")
                    for _ in range(5):
                        await asyncio.sleep(0)
            for name, at, done, outcome in customers:
                if at == step:
                    tasks[name] = asyncio.ensure_future(shop.buy(name))
                    for _ in range(5):
                        await asyncio.sleep(0)
        out = []
        for name, *_ in customers:
            try:
                out.append(await asyncio.wait_for(tasks[name], 1))
            except asyncio.CancelledError:
                out.append("cancelled")
            except asyncio.TimeoutError:
                out.append("never finished")
            except ConnectionError:
                out.append("ConnectionError")
        return [out, list(shop.sold), shop.left, asked]

    return asyncio.run(main())


def cases():
    rows = [
        (2, [["ann", 0, 1, "ok"], ["bob", 2, 3, "ok"], ["cy", 4, 5, "ok"]], "one after the other"),
        (1, [["ann", 0, 5, "ok"], ["bob", 1, 6, "ok"]], "two want the last seat"),
        (2, [["ann", 0, 9, "ok"], ["bob", 1, 5, "ok"]], "paying at the same time"),
        (1, [["ann", 0, 2, "no"], ["bob", 3, 4, "ok"]], "the card is refused"),
        (1, [["ann", 0, 2, "ConnectionError"], ["bob", 3, 4, "ok"]], "paying fails"),
        (1, [["ann", 0, 2, "cancelled"], ["bob", 3, 4, "ok"]], "the customer goes away"),
        (1, [["ann", 0, 5, "no"], ["bob", 1, 2, "ok"], ["cy", 6, 7, "ok"]], "taken for now, free later"),
        (0, [["ann", 0, 1, "ok"]], "sold out from the start"),
        (3, [[f"c{i}", i, 20 + i, "ok"] for i in range(8)], "eight customers, three seats"),
    ]
    return [{"seats": s, "customers": c, "_name": n} for s, c, n in rows]


def build():
    return Problem(slug="repair_ticket_shop", title="Repair: More tickets than seats", difficulty="hard",
                   summary="existing code, debugging, concurrency", params=["seats", "customers"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
With one free seat, this happens in the old code:

| Step | Ann | Bob | `left` |
|---|---|---|---|
| 1 | sees 1, begins to pay | | 1 |
| 2 | | sees 1, begins to pay | 1 |
| 3 | has paid, gets a ticket | | 0 |
| 4 | | has paid, gets a ticket | -1 |

Between the check and the change stands an `await`, and there, others get a turn. One thread doesn't protect you from this. The rule: what you checked before an `await` may no longer be true after it.

The repair reserves the seat **before** the `await`. Between the check and `self.left -= 1`, nobody else can run. In exchange, you have to give the seat back whenever the payment didn't work, and `finally` catches all the ways out, including a cancelled task.

Many real systems work this way, with a time limit on the reservation.

```python
class TicketShop:
    def __init__(self, seats, pay):
        self.left = seats
        self.pay = pay
        self.sold = []

    async def buy(self, customer):
        if self.left == 0:
            return False
        self.left -= 1                          # reserve before the first await
        paid = False
        try:
            paid = await self.pay(customer)
        finally:
            if not paid:
                self.left += 1                  # not paid, failed or cancelled
        if paid:
            self.sold.append(customer)
        return paid
```

# 17 · Performance and memory
Professional: Profile first, remove quadratic work and store numbers compactly.

## Measure before you optimize
id: py_profiling
minutes: 11
summary: Find the slow part with a profiler, check how it grows, and remove the hidden loops.
concepts: perf_counter, cProfile, complexity, running totals

> [!NOTE]
> After this chapter you can:
> - measure where the time goes before you change anything (lab *Speed up a slow report*)
> - measure memory, and store many numbers in little space (labs *Store a compact time series* and *Challenge: Count visitors in a small space*)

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
- Go through the function line by line. How much work does each line do for one event: a fixed amount, or more with a longer list?
- Four lines do too much. The table at the end of the lesson has a cure for each.
- What changes in the total, when the window moves on by one event?
- After each repair, compare the results with the old version, and measure again.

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
- You have 24 bytes for each point. How many numbers of 8 bytes are that? Which container stores them without an object for each?
- Adding up a range takes too long. What can you store instead of the values, so that a sum becomes a single subtraction?
- How do you find the two ends of the range quickly? The timestamps never decrease.
- Try `total` for a range that starts before the first point, and for an empty series.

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

## Challenge: Count visitors in a small space
id: count_visitors
difficulty: hard
minutes: 25
concepts: challenge, choose the method

A website gives each visitor a number from 0 up to, but not including, `size`. In the evening, you want to know how many **different** visitors came. `visits` is an **iterator** over the numbers of the visits, and the same number can come many times.

Write `count_visitors(visits, size)`, which returns that count.

A set would be the first idea. But the small machine that does this has no room for it. For a `size` of 40 million, your function may use at most **10 MB** of memory. It may go through `visits` only once, and it must need less than about a microsecond per visit on a normal computer.

These tools are new. You may need some of them, or none:

| Tool | What it does |
|---|---|
| `1 << 3` | 8: the number whose bit 3 is set, counting from 0 |
| `a & b` | keeps the bits that are set in both; the result is 0 if there are none |
| `a \| b` | sets the bits that are set in at least one; `a \|= b` stores the result in `a` |

### Hints
- How much memory does a set with 300 000 numbers need? The lesson about memory shows how to find out with `tracemalloc`.
- What do you really have to remember about each possible visitor? How many different answers are there to that question?
- 40 million visitors, 10 million bytes. How many visitors must share one byte?
- Which byte belongs to visitor 19, and which bit in it? `divmod(19, 8)` gives both.

### Starter
```python
def count_visitors(visits, size):
    pass
```

### Solution
```python
def count_visitors(visits, size):
    seen = bytearray((size + 7) // 8)           # one bit per possible visitor
    count = 0
    for visitor in visits:
        position = visitor >> 3                 # the same as visitor // 8
        bit = 1 << (visitor & 7)                # visitor & 7 is visitor % 8
        if not seen[position] & bit:
            seen[position] |= bit
            count += 1
    return count
```

### Files
```python file=problem.py
import signal
import time
import tracemalloc

from gymkit.spec import Problem


def numbers(visits):
    """A list, or {"n": visits, "different": k, "size": s} for a long stream that isn't stored anywhere."""
    if isinstance(visits, list):
        yield from visits
        return
    different, step, size = visits["different"], visits["step"], visits["size"]
    for i in range(visits["n"]):
        yield (i % different) * step % size


def _limited(fn, seconds=5):
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is a list searched for each visit?")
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


def reference(visits, size):
    return [len(set(numbers(visits))) if isinstance(visits, list) else visits["different"], "ok"]


def call(module, args):
    visits, size = args
    if isinstance(visits, list):
        return [module.count_visitors(numbers(visits), size), "ok"]
    tracemalloc.start()
    try:
        got = _limited(lambda: module.count_visitors(numbers(visits), size), 20)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    if peak > 10_000_000:
        return [got, f"used {peak / 1_000_000:.0f} MB, the limit is 10 MB"]
    begin = time.perf_counter()
    module.count_visitors(numbers(visits), size)
    took = time.perf_counter() - begin
    return [got, "ok" if took < 3 else f"took {took:.1f} s"]


def cases():
    small = [([], 0), ([], 10), ([0], 1), ([3, 3, 3], 4), ([0, 7, 8, 15, 16, 7, 0], 17), (list(range(100)) * 2, 100), ([9, 1, 17], 18)]
    # 39_999_983 is prime to the step, so the first `different` numbers are all different.
    big = {"n": 400_000, "different": 300_000, "step": 7_919, "size": 39_999_983}
    return [{"visits": v, "size": s} for v, s in small] + [{"visits": big, "size": 40_000_000, "_name": "40 million possible visitors"}]


def build():
    return Problem(slug="count_visitors", title="Challenge: Count visitors in a small space", difficulty="hard",
                   summary="challenge, choose the method", params=["visits", "size"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
| Way | Memory for 40 million possible visitors |
|---|---|
| a set of 300 000 numbers | about 25 MB, and it grows with each new visitor |
| a list of `True` and `False` | 320 MB |
| a `bytearray`, one byte each | 40 MB |
| a `bytearray`, one **bit** each | 5 MB, however many come |

About each visitor, there is only one question: seen or not? That's one bit, and eight of them fit into a byte. This is called a **bitmap**. Databases use it to answer questions about millions of rows.

It's the right choice if the numbers are small enough and close together. For a hundred visitors with numbers up to a billion, the set is far smaller. If you don't need the exact count, there are methods such as HyperLogLog that need only a few kilobytes.

```python
def count_visitors(visits, size):
    seen = bytearray((size + 7) // 8)           # one bit per possible visitor
    count = 0
    for visitor in visits:
        position = visitor >> 3                 # the same as visitor // 8
        bit = 1 << (visitor & 7)                # visitor & 7 is visitor % 8
        if not seen[position] & bit:
            seen[position] |= bit
            count += 1
    return count
```

# 18 · Project 3 · A build tool
Professional project: order targets, skip what hasn't changed, run the rest in parallel, show the progress on a web page and install it as a command.

## Order work by dependencies
id: py_project
minutes: 12
summary: Bring tasks into an order in which every task comes after the ones it needs, and detect cycles.
concepts: graphs, topological sort, cycles, build tools

> [!NOTE]
> After this chapter you can:
> - order work by its dependencies and do independent things in parallel (labs *Order the build* and *Run the build in parallel*)
> - skip work whose input hasn't changed (lab *Skip unchanged targets*)
> - decide between inheritance and composition
> - answer HTTP requests (lab *The status page*)
> - build, test and install a larger program

In this last chapter you build the core of a **build tool**, the kind of program that compiles a large project. It knows a list of targets and what each one depends on. It has to find a valid order, skip what hasn't changed, and do independent things at the same time. Those are the first three labs. Then the parts become a program that you can install.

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

For everyday use, the standard library has this ready. It takes the same kind of dict:

```pycon
>>> from graphlib import TopologicalSorter
>>> list(TopologicalSorter({"ml": ["stats"], "stats": ["calc"], "calc": []}).static_order())
['calc', 'stats', 'ml']
```

It raises a `CycleError` if there is a cycle. In the next lab you write it yourself, since there you have to choose among several valid orders.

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
- What must be true about a target, so that it can be built next? How can you know that without looking through its list again and again?
- When a target is done, whose situation changes? Prepare a table that answers this directly.
- Several targets are often ready at once, and you always need the smallest name. Which structure is made for that?
- A name appears twice in a dependency list. What does that do to your count?
- How do you recognize a cycle at the end? What do all targets in it, and behind it, have in common?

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
- What do you need to know before you can compute a target's key? In which order does that force you to work?
- The names can be listed in any order, and a chain can be 50 000 long. What happens to a recursive function there?
- You've already written something that puts targets in the right order. The standard library has it, too.
- Do one target with two equal dependencies by hand. Which lines go into the digest?
- A target counts as changed if its key differs. What about one that isn't in the cache?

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

It's better to **refill**: whenever *any* task finishes, start the next one right away. You know the tool from chapter 16. `asyncio.wait(..., return_when=FIRST_COMPLETED)` returns as soon as something has finished.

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
- Take the counts and the ready names from the lab *Order the build*. What takes the place of "take the next one", if up to `workers` builds run at once?
- When do you have to look for new work? Which function wakes you as soon as **any** task has finished?
- How do you get from a finished task back to its target's name, and how do you learn whether it failed?
- What do you do for the users of a failed target? Perhaps nothing at all: which targets are left over at the end?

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

## Inherit or contain?
id: py_composition
minutes: 12
summary: Decide whether a class should be a special kind of another one, or simply have one.
concepts: inheritance, composition, Protocol, class design

You've written the three difficult parts of the build tool. Before they become one program, there is a question of design. The tool should run real commands. The tests should run fake ones, because nobody wants to wait. And perhaps one day it should run them on another computer. Where does that difference go?

One answer is **inheritance**. A class can take over everything from another one and replace some of it:

```text
class Builder:                      class LoudBuilder(Builder):
    def run(self, name): ...            def run(self, name): ...     # replaces run
    def build(self, names): ...                                      # build is taken over
```

That's short. But now somebody wants a builder that works on another computer, one that prints, and one that does both. Each combination needs a class of its own. And if `Builder.build` changes the way it calls `run`, the subclasses break without having been touched.

The other answer is **composition**. The builder *has* something that runs commands, and you hand it over:

```python
class Builder:
    def __init__(self, execute):
        self.execute = execute                  # anything you can call with a command

    def build(self, commands):
        return [c for c in commands if self.execute(c) == 0]


def loud(execute):
    """Wraps any executor. Works for all of them, also for future ones."""
    def run(command):
        print("run", command, end="; ")
        return execute(command)
    return run


def fake(command):                              # for the tests: nothing really runs
    return 1 if command == "broken" else 0


assert Builder(fake).build(["a", "broken"]) == ["a"]
print(Builder(loud(fake)).build(["a", "b"]))
```

The program prints `run a; run b; ['a', 'b']`.

`Builder` doesn't know what it was given. New kinds of executors need no change in it, and they can be combined.

**How do you choose?** Say it as a sentence:

| Sentence | Choose | Example |
|---|---|---|
| "An X **is** a special Y, everywhere where a Y is expected" | inheritance | a `ConfigError` is an `Exception` |
| "An X **has** a Y" or "**uses** a Y" | composition | a builder has a cache |
| "An X can be used like a Y, but they have nothing in common inside" | a `Protocol`, from chapter 7 | a file and a `StringIO` |

If you aren't sure, begin with composition. It's easier to change later.

Inheritance is right when a library asks for it. You derive from `Exception` for errors of your own, and in the next lessons from `BaseHTTPRequestHandler`, which does everything about HTTP except the answers.

If you replace a method and still need the original, call it with `super()`:

```pycon
>>> class Shelf(dict):
...     def __missing__(self, key):             # dict calls this for an unknown key
...         return 0
...     def copy(self):
...         return Shelf(super().copy())        # dict's own copy would return a plain dict
>>> Shelf(tea=3).copy()["milk"]
0
```

> [!TIP]
> More than two levels of inheritance are a warning sign. To understand one method, the reader has to look into three or four classes.

## Tasks that belong together
id: py_task_groups
minutes: 12
summary: Use TaskGroup and asyncio.timeout so that no task is forgotten and no error gets lost.
concepts: TaskGroup, asyncio.timeout, structured concurrency, Semaphore

In `run_build`, you kept a dict of running tasks and waited for the next one to finish. It's exact, and it's a lot of bookkeeping. Forget one line, and a task goes on running after your function has returned, or an exception disappears.

Python 3.11 has a tool that does the bookkeeping:

```text
async with asyncio.TaskGroup() as group:
    group.create_task(download("a"))
    group.create_task(download("b"))
# here, both are finished, whatever happened
```

The block doesn't end before all tasks of the group have ended. If one raises an exception, the others are cancelled, and the exception comes out of the block. No task can outlive the block it was started in. This idea is called **structured concurrency**. It does for tasks what `with open(...)` does for files.

| You want | Tool | If one fails |
|---|---|---|
| all results, or stop at the first error | `TaskGroup` | the others are cancelled |
| every result, errors included | `gather(..., return_exceptions=True)` | the others go on |
| to react as soon as the first one is done | `asyncio.wait(..., FIRST_COMPLETED)` | you decide |
| a limit in time for a whole block | `async with asyncio.timeout(5):` | a `TimeoutError` after the block was cancelled |
| at most `n` at once | `async with asyncio.Semaphore(n):` | |

For the build, there is an elegant way: **each target gets its own task, and first waits for the tasks of the targets it needs.** Nobody has to count what is still open. This program needs Python 3.11 or newer:

```python
import asyncio


async def build_all(needs, build, workers):
    """needs: name -> what it needs. Each name comes after everything it needs."""
    slots = asyncio.Semaphore(workers)
    tasks = {}

    async def one(name):
        for needed in needs[name]:
            if not await tasks[needed]:         # a finished task gives its result again and again
                return False
        async with slots:                       # wait for a free place only now
            try:
                async with asyncio.timeout(0.2):
                    await build(name)
            except (OSError, TimeoutError):
                return False
        return True

    async with asyncio.TaskGroup() as group:
        for name in needs:
            tasks[name] = group.create_task(one(name))
    return {name: task.result() for name, task in tasks.items()}


async def build(name):
    if name == "hangs":
        await asyncio.sleep(60)


plan = {"data": [], "hangs": [], "report": ["data"], "site": ["report", "hangs"]}
print(asyncio.run(build_all(plan, build, workers=2)))
```

The program prints `{'data': True, 'hangs': False, 'report': True, 'site': False}`.

`one` catches the errors it expects and returns `False`, so a failed target doesn't cancel the others. A bug, such as a `KeyError`, isn't caught. It stops the group and comes to light.

Look at the place of the semaphore. If a target took a slot *first* and then waited for what it needs, all slots could be taken by targets that are waiting, and nothing would ever go on. That is a **deadlock**. So wait first, then take the slot.

An exception from a `TaskGroup` comes in a parcel, an `ExceptionGroup`, since several tasks can fail at the same time. You catch it with `except* ValueError:`.

## Answer HTTP requests
id: py_http_server
minutes: 13
summary: Write the server side of HTTP: turn a request into a status, headers and a body.
concepts: HTTP server, routing, status codes, handlers, frameworks

A long build runs, and you want to see how far it is, perhaps from another window. A web page is a good place for that. In chapter 15 you sent requests. Now you answer them.

A web server repeats four steps, whatever it's written in:

```mermaid
flowchart LR
    A["Request arrives<br/>GET /status.json"] --> B["Which function<br/>is responsible?"]
    B --> C["The function<br/>calculates an answer"]
    C --> D["Status, headers<br/>and body go back"]
```

The third step is yours. Write it as a pure function: method and path go in, status, headers and body come out. Then you can test it without a network:

```python
import json

states = {"data": "built", "report": "running"}


def respond(path):
    """Returns (status, content type, body)."""
    if path == "/status.json":
        return 200, "application/json", json.dumps(states).encode()
    return 404, "text/plain; charset=utf-8", b"not found"


status, kind, body = respond("/status.json")
assert (status, kind) == (200, "application/json")
assert json.loads(body)["report"] == "running"
print(status, len(body), respond("/nope")[0])
```

The program prints `200 38 404`. No server was needed for that.

**Now with a real server.** The handler turns the result of `respond` into bytes on the network. The program also plays the visitor and asks for the page once. A browser page can't start a server, so run it on your computer. Save it as `progress.py` and type `python3 progress.py` in the terminal (`py progress.py` on Windows):

```text
# progress.py
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

states = {"data": "built", "report": "running"}


def respond(path):
    """Returns (status, content type, body)."""
    if path == "/status.json":
        return 200, "application/json", json.dumps(states).encode()
    return 404, "text/plain; charset=utf-8", b"not found"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, kind, body = respond(self.path)
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


assert respond("/nope")[0] == 404               # tested without any server

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/status.json", timeout=5) as response:
    print(json.load(response)["report"])
server.shutdown()
server.server_close()
```

It prints `running`. To see it in your own browser, use port 8000 instead of 0, and replace everything from `threading.Thread` on by `server.serve_forever()`. Start it again and open `http://127.0.0.1:8000/status.json`. Ctrl+C in the terminal stops the server.

| Part | Meaning |
|---|---|
| `do_GET`, `do_POST` | called for a request with this method |
| `self.path` | the address without the server's name, with everything after `?` |
| `Content-Type` | tells the browser what the bytes are |
| `Content-Length` | how many bytes follow, so that the client knows when it has everything |
| `"127.0.0.1"` | only this computer can connect; `"0.0.0.0"` means everybody in the network can |

**Which status?** The client's program decides by the number and not by your text. So don't answer a mistake with 200 and the word "error":

| Situation | Status |
|---|---|
| here it is | 200 |
| there is no such page | 404 |
| the page exists, but not for this method | 405, with the header `Allow: GET` |
| what you sent makes no sense | 400 |
| something broke on the server | 500, without details for the stranger |

`http.server` is made for small tools on your own computer. For a public website, use a framework such as FastAPI, Flask or Django behind a proper server. They take over routing, checking the input and much of the security. But the core is what you've just seen: a function from a request to a response.

## The status page
id: status_page
difficulty: medium
minutes: 25
concepts: HTTP, routing, HTML, escaping

Write `respond(method, path, states)` for the build tool. `states` is a dict from the name of a target to its state, in the order in which they should be shown. Return `(status, headers, body)`. `headers` is a dict, and `body` is `bytes` in UTF-8.

| Request | Answer |
|---|---|
| `GET /` | 200, an HTML page as described below |
| `GET /status.json` | 200, the dict `states` as JSON |
| `GET /target/NAME` | 200, the state of this target as plain text; 404 if there is no such target |
| any other path | 404 |
| any method but `GET` and `HEAD` | 405, for every path, with the header `Allow: GET, HEAD` |

- Each answer has the headers `Content-Type` and `Content-Length`. The types are `text/html; charset=utf-8`, `application/json` and, for everything else, errors too, `text/plain; charset=utf-8`.
- `HEAD` gives the same as `GET`, with an empty body. `Content-Length` still says how long the body **would** be.
- Ignore a `?` in the path and everything after it.
- `NAME` is encoded: a space arrives as `%20` and `é` as `%C3%A9`. `urllib.parse.unquote` turns it back. A name can contain any characters, even `/` or `?`, which arrive as `%2F` and `%3F`.
- The HTML page contains one row for each target, exactly like this: `<tr><td>NAME</td><td>STATE</td></tr>`. The first line of the page, `<!doctype html>`, and the rest are up to you. Names come from a file that somebody else may have written, so they must not be able to change the page.

### Hints
- Write one function that builds an answer from a status, a type and a body. How many places then need to know about `Content-Length`?
- Handle `GET` completely, and test it. What is the smallest change that turns such an answer into one for `HEAD`?
- In which order do you cut off the `?` and decode `%3F`? Try a target named `a?b`.
- `Content-Length` counts bytes. How many has `é`?

### Starter
```python
def respond(method, path, states):
    return 404, {}, b""
```

### Solution
```python
import html
import json
from urllib.parse import unquote

TEXT = "text/plain; charset=utf-8"


def answer(status, kind, text):
    body = text.encode("utf-8")
    return status, {"Content-Type": kind, "Content-Length": str(len(body))}, body


def page(states):
    rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(state)}</td></tr>" for name, state in states.items()
    )
    return f"<!doctype html>\n<title>Build</title>\n<table>\n{rows}\n</table>\n"


def get(path, states):
    path = path.partition("?")[0]               # first cut, then decode: a name may contain %3F
    if path == "/":
        return answer(200, "text/html; charset=utf-8", page(states))
    if path == "/status.json":
        return answer(200, "application/json", json.dumps(states))
    if path.startswith("/target/"):
        name = unquote(path.removeprefix("/target/"))
        if name in states:
            return answer(200, TEXT, states[name])
    return answer(404, TEXT, "not found")


def respond(method, path, states):
    if method not in ("GET", "HEAD"):
        status, headers, body = answer(405, TEXT, "only GET and HEAD")
        return status, {**headers, "Allow": "GET, HEAD"}, body
    status, headers, body = get(path, states)
    return status, headers, b"" if method == "HEAD" else body
```

### Files
```python file=problem.py
import json
import re
from urllib.parse import unquote_to_bytes

from gymkit.spec import Problem

NAMED = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"}
PLAIN = "text/plain; charset=utf-8"


def reference(requests, states):
    out = []
    for method, path in requests:
        path = path.split("?")[0]
        name = unquote_to_bytes(path[8:]).decode() if path[:8] == "/target/" else None
        if method not in ("GET", "HEAD"):
            row = [405, PLAIN, "GET, HEAD", "some text"]
        elif path == "/":
            row = [200, "text/html; charset=utf-8", None, [["".join(NAMED.get(c, c) for c in x) for x in item] for item in states.items()]]
        elif path == "/status.json":
            row = [200, "application/json", None, list(map(list, states.items()))]
        elif name is not None and name in states:
            row = [200, PLAIN, None, states[name]]
        else:
            row = [404, PLAIN, None, "some text"]
        if method == "HEAD":
            row[3] = "empty"
        out.append([*row, "ok"])
    return out


def content(status, kind, body):
    if status != 200:
        return "some text" if body else "empty"
    text = body.decode("utf-8")
    if kind == "application/json":
        return list(map(list, json.loads(text).items()))
    if kind.startswith("text/html"):
        if not text.lower().startswith("<!doctype html>"):
            return "the page doesn't begin with <!doctype html>"
        rows = re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td></tr>", text, re.S)
        return [[cell.replace("&#39;", "&#x27;") for cell in row] for row in rows]
    return text


def call(module, args):
    requests, states = args
    out = []
    for method, path in requests:
        status, headers, body = module.respond(method, path, dict(states))
        headers = {k.lower(): v for k, v in headers.items()}
        length = str(headers.get("content-length"))
        if method == "HEAD":
            real = len(module.respond("GET", path, dict(states))[2])
            shown = "empty" if body == b"" else "a body"
        else:
            real, shown = len(body), content(status, headers.get("content-type", ""), body)
        out.append([status, headers.get("content-type"), headers.get("allow"), shown,
                    "ok" if length == str(real) else f"Content-Length is {length}, the body has {real} bytes"])
    return out


def cases():
    states = {"data": "built", "a report": "running", "café": "waiting", "a?b/c": "failed"}
    evil = {"<script>alert('x')</script>": "built", "a&b": "\"done\""}
    rows = [
        ([["GET", "/"], ["GET", "/status.json"]], states, "the page and the JSON"),
        ([["GET", "/target/data"], ["GET", "/target/nope"], ["GET", "/target/"], ["GET", "/target"]], states, "one target"),
        ([["GET", "/target/a%20report"], ["GET", "/target/caf%C3%A9"], ["GET", "/target/a%3Fb%2Fc"]], states, "encoded names"),
        ([["GET", "/?x=1"], ["GET", "/status.json?t=5"], ["GET", "/target/data?a=/b"]], states, "with a question mark"),
        ([["GET", "/nope"], ["GET", "/status"], ["GET", "//"]], states, "unknown pages"),
        ([["HEAD", "/"], ["HEAD", "/status.json"], ["HEAD", "/nope"], ["HEAD", "/target/data"]], states, "HEAD"),
        ([["POST", "/"], ["DELETE", "/target/data"], ["PUT", "/nope"]], states, "other methods"),
        ([["GET", "/"], ["GET", "/status.json"]], evil, "dangerous names"),
        ([["GET", "/"], ["GET", "/status.json"]], {}, "no targets"),
    ]
    return [{"requests": r, "states": s, "_name": n} for r, s, n in rows]


def build():
    return Problem(slug="status_page", title="The status page", difficulty="medium",
                   summary="HTTP, routing, HTML, escaping", params=["requests", "states"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`answer` is the only place that turns text into bytes, so the length is always the length of the bytes. For `é`, the number of characters would be one too small, and the browser would cut off the end of the page.

`HEAD` needs one line, because `get` has already calculated everything, the length included.

First cut at `?`, then decode. The other way round, a target named `a?b` arrives as `a%3Fb`, becomes `a?b`, and then loses its end.

If you check the method after the path, `PUT /nope` gives 404. That isn't wrong in general, but the task says 405 for every path.

```python
import html
import json
from urllib.parse import unquote

TEXT = "text/plain; charset=utf-8"


def answer(status, kind, text):
    body = text.encode("utf-8")
    return status, {"Content-Type": kind, "Content-Length": str(len(body))}, body


def page(states):
    rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(state)}</td></tr>" for name, state in states.items()
    )
    return f"<!doctype html>\n<title>Build</title>\n<table>\n{rows}\n</table>\n"


def get(path, states):
    path = path.partition("?")[0]               # first cut, then decode: a name may contain %3F
    if path == "/":
        return answer(200, "text/html; charset=utf-8", page(states))
    if path == "/status.json":
        return answer(200, "application/json", json.dumps(states))
    if path.startswith("/target/"):
        name = unquote(path.removeprefix("/target/"))
        if name in states:
            return answer(200, TEXT, states[name])
    return answer(404, TEXT, "not found")


def respond(method, path, states):
    if method not in ("GET", "HEAD"):
        status, headers, body = answer(405, TEXT, "only GET and HEAD")
        return status, {**headers, "Allow": "GET, HEAD"}, body
    status, headers, body = get(path, states)
    return status, headers, b"" if method == "HEAD" else body
```

## Build the build tool
id: py_build_app
minutes: 35
summary: Assemble the final project: an installable build tool that runs real commands, remembers results and shows its progress.
concepts: project, asyncio, subprocess, packaging, HTTP

This is the last project. It uses something from nearly every chapter:

| File | Does | Comes from |
|---|---|---|
| `config.py` | reads and checks `build.toml`, brings the targets into order | dataclasses, validation, *Order the build* |
| `cache.py` | remembers the key of each target | hashing, safe files, *Skip unchanged targets* |
| `runner.py` | builds several targets at once | `TaskGroup`, timeouts, *Run the build in parallel* |
| `status.py` | shows the progress | HTTP, escaping, *The status page* |
| `cli.py` | connects everything | `argparse`, exit codes |

A project that uses the tool describes its targets in a file `build.toml`:

```text
[targets.data]
run = ["python", "make_data.py"]
inputs = ["make_data.py"]
output = "data.csv"

[targets.report]
run = ["python", "make_report.py", "data.csv"]
inputs = ["make_report.py"]
needs = ["data"]
output = "report.html"
```

```text
$ minibuild
2 built
$ minibuild
2 unchanged
```

You need Python 3.11 or newer, because `tomllib`, `TaskGroup` and `hashlib.file_digest` are new there. Create a folder `minibuild-project` with these files:

```text
# pyproject.toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "minibuild"
version = "0.1.0"
description = "Builds targets in the right order, in parallel, and skips what has not changed."
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = ["pytest", "ruff", "mypy"]

[project.scripts]
minibuild = "minibuild.cli:main"

[tool.setuptools]
packages = ["minibuild"]

[tool.ruff]
line-length = 110

[tool.ruff.lint]
select = ["E", "F", "I", "B"]

[tool.mypy]
strict = true
packages = ["minibuild"]
```

```text
# .gitignore
.venv/
__pycache__/
*.egg-info/
.minibuild.json
```

```text
# minibuild/__init__.py
"""A small build tool: the right order, in parallel, and only what has changed."""
```

```text
# minibuild/config.py
"""Reads build.toml and checks it before anything runs."""

import graphlib
import tomllib
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Target:
    name: str
    run: tuple[str, ...]
    output: str
    inputs: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()


def texts(name: str, field: str, value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"{name}: {field} must be a list of texts")
    return tuple(value)


def make_target(name: str, table: object) -> Target:
    if not isinstance(table, dict):
        raise ConfigError(f"{name}: expected a table")
    unknown = table.keys() - {"run", "output", "inputs", "needs"}
    if unknown:
        raise ConfigError(f"{name}: unknown field {min(unknown)!r}")
    run = texts(name, "run", table.get("run"))
    output = table.get("output")
    if not run or not isinstance(output, str):
        raise ConfigError(f"{name}: run and output are required")
    return Target(name, run, output, texts(name, "inputs", table.get("inputs", [])),
                  texts(name, "needs", table.get("needs", [])))


def load_targets(path: Path) -> dict[str, Target]:
    """The targets by name, ordered so that each one comes after those it needs."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path.name}: {e}") from None
    tables = data.get("targets")
    if not isinstance(tables, dict):
        raise ConfigError(f"{path.name}: there are no [targets.NAME] sections")
    targets = {name: make_target(name, table) for name, table in tables.items()}
    for target in targets.values():
        for needed in target.needs:
            if needed not in targets:
                raise ConfigError(f"{target.name} needs {needed!r}, which doesn't exist")
    try:
        order = list(graphlib.TopologicalSorter({t.name: t.needs for t in targets.values()}).static_order())
    except graphlib.CycleError as e:
        raise ConfigError("a circle: " + " needs ".join(reversed(e.args[1]))) from None
    return {name: targets[name] for name in order}
```

```text
# minibuild/cache.py
"""Remembers with which key each target was built last."""

import hashlib
import json
import os
from pathlib import Path

from minibuild.config import Target


class Cache:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.keys: dict[str, str] = {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return                              # a missing or damaged cache only costs time
        if isinstance(data, dict):
            self.keys = data

    def is_current(self, name: str, key: str) -> bool:
        return self.keys.get(name) == key

    def remember(self, name: str, key: str) -> None:
        self.keys[name] = key
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(self.keys, indent=1), encoding="utf-8")
        os.replace(temporary, self.path)


def target_key(folder: Path, target: Target, needed_keys: list[str]) -> str:
    """Changes if the command, the output's name, an input file or something it needs has changed."""
    files = {}
    for name in sorted(target.inputs):
        with open(folder / name, "rb") as f:
            files[name] = hashlib.file_digest(f, "sha256").hexdigest()
    facts = json.dumps([target.run, target.output, files, sorted(needed_keys)])
    return hashlib.sha256(facts.encode()).hexdigest()
```

```text
# minibuild/runner.py
"""Builds the targets, several at a time."""

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

from minibuild.cache import Cache, target_key
from minibuild.config import Target

Execute = Callable[[tuple[str, ...], Path], Awaitable[int]]


async def execute(command: tuple[str, ...], folder: Path) -> int:
    """Run a command in the folder and return its exit code. No shell is involved."""
    process = await asyncio.create_subprocess_exec(*command, cwd=folder)
    try:
        return await process.wait()
    finally:
        if process.returncode is None:          # the time is up, or the build was stopped
            process.kill()
            await process.wait()


class Builder:
    def __init__(self, folder: Path, targets: dict[str, Target], cache: Cache,
                 workers: int = 4, seconds: float = 600, execute: Execute = execute) -> None:
        self.folder = folder
        self.targets = targets
        self.cache = cache
        self.workers = workers
        self.seconds = seconds
        self.execute = execute
        self.states = {name: "waiting" for name in targets}

    async def build_all(self) -> bool:
        """Returns True if every target is up to date afterwards."""
        slots = asyncio.Semaphore(self.workers)
        tasks: dict[str, asyncio.Task[str | None]] = {}
        async with asyncio.TaskGroup() as group:
            for name, target in self.targets.items():       # what it needs comes first
                needed = [tasks[n] for n in target.needs]
                tasks[name] = group.create_task(self.build(target, needed, slots))
        return all(task.result() is not None for task in tasks.values())

    async def build(self, target: Target, needed: list[asyncio.Task[str | None]],
                    slots: asyncio.Semaphore) -> str | None:
        """Returns the target's key, or None if it couldn't be built."""
        needed_keys = [await task for task in needed]
        keys = [key for key in needed_keys if key is not None]
        if len(keys) < len(needed_keys):
            self.states[target.name] = "skipped"
            return None
        async with slots:
            try:
                key = target_key(self.folder, target, keys)
                output = self.folder / target.output
                if self.cache.is_current(target.name, key) and output.exists():
                    self.states[target.name] = "unchanged"
                    return key
                self.states[target.name] = "running"
                async with asyncio.timeout(self.seconds):
                    code = await self.execute(target.run, self.folder)
                if code != 0 or not output.exists():
                    self.states[target.name] = "failed"
                    return None
                self.cache.remember(target.name, key)
            except OSError:                     # also a TimeoutError, or a missing input
                self.states[target.name] = "failed"
                return None
        self.states[target.name] = "built"
        return key
```

```text
# minibuild/status.py
"""A small web page that shows how far the build is."""

import html
import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HTML = "text/html; charset=utf-8"


def respond(path: str, states: dict[str, str]) -> tuple[int, str, bytes]:
    """Pure: the status, the content type and the body for one GET request."""
    states = dict(states)                       # the build goes on while we read
    if path == "/status.json":
        return 200, "application/json", json.dumps(states).encode()
    if path != "/":
        return 404, HTML, b"<h1>Not found</h1>"
    rows = "".join(f"<tr><td>{html.escape(name)}</td><td>{html.escape(state)}</td></tr>"
                   for name, state in states.items())
    page = f"<!doctype html><title>Build</title><meta http-equiv=refresh content=1><table>{rows}</table>"
    return 200, HTML, page.encode()


@contextmanager
def status_page(states: dict[str, str], port: int) -> Iterator[str]:
    """Serve the page while the with block runs. Only this computer can open it."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, kind, body = respond(self.path, states)
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
```

```text
# minibuild/cli.py
"""The command line. Installed as the command minibuild."""

import argparse
import asyncio
import sys
from collections import Counter
from pathlib import Path

from minibuild.cache import Cache
from minibuild.config import ConfigError, load_targets
from minibuild.runner import Builder
from minibuild.status import status_page


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="minibuild")
    parser.add_argument("--file", type=Path, default=Path("build.toml"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--status", type=int, metavar="PORT", help="show the progress on a web page")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    folder = args.file.resolve().parent
    try:
        builder = Builder(folder, load_targets(args.file), Cache(folder / ".minibuild.json"), args.workers)
        if args.status is None:
            ok = asyncio.run(builder.build_all())
        else:
            with status_page(builder.states, args.status) as address:
                print(f"progress: {address}", file=sys.stderr)
                ok = asyncio.run(builder.build_all())
    except (ConfigError, OSError) as e:
        print(f"minibuild: {e}", file=sys.stderr)
        return 1
    for name, state in builder.states.items():
        if state in ("failed", "skipped"):
            print(f"{state}: {name}", file=sys.stderr)
    print(", ".join(f"{n} {state}" for state, n in sorted(Counter(builder.states.values()).items())))
    return 0 if ok else 1
```

**Read it like a reviewer.** For each of these decisions, say why it was made before you open the answer:

| Decision | Why |
|---|---|
| `Builder` gets `execute` as a parameter | the tests hand over a fake one, so nothing really runs |
| commands are lists, and there is no shell | a file name with a space or a `;` stays a file name |
| the whole `build.toml` is checked first | a typo shouldn't show up after an hour of building |
| the key contains the keys of the needed targets | a change deep down reaches everything above it |
| the cache is written after each target | after a crash, the finished targets don't start again |
| a damaged cache is ignored | the worst result is a slower build |
| the web server listens on `127.0.0.1` | nobody else in the network can look |

`graphlib` comes with Python and does what you did by hand in *Order the build*. Now that you know how it works, use the finished one.

The cache is replaced in one step, as in chapter 13. In small, it works like this:

```python
import json
import os
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "cache.json"
    for keys in ({"data": "a1"}, {"data": "a1", "report": "f7"}):
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(keys), encoding="utf-8")
        os.replace(temporary, path)             # the old file or the new one, never half of it
    print(json.loads(path.read_text(encoding="utf-8")), os.listdir(folder))
```

The program prints `{'data': 'a1', 'report': 'f7'} ['cache.json']`.

**The tests:**

```text
# tests/test_config.py
import pytest

from minibuild.config import ConfigError, load_targets


def load(tmp_path, text):
    path = tmp_path / "build.toml"
    path.write_text(text, encoding="utf-8")
    return load_targets(path)


def test_needed_targets_come_first(tmp_path):
    targets = load(tmp_path, """
        [targets.report]
        run = ["make-report"]
        output = "report.txt"
        needs = ["data"]

        [targets.data]
        run = ["make-data"]
        output = "data.txt"
    """)
    assert list(targets) == ["data", "report"]


@pytest.mark.parametrize("text, message", [
    ("[targets", "build.toml"),
    ("x = 1", "no .targets.NAME. sections"),
    ("[targets.a]\nrun = 'x'\noutput = 'a'", "a: run must be a list of texts"),
    ("[targets.a]\nrun = ['x']", "a: run and output are required"),
    ("[targets.a]\nrun = ['x']\noutput = 'a'\nneed = ['b']", "a: unknown field 'need'"),
    ("[targets.a]\nrun = ['x']\noutput = 'a'\nneeds = ['b']", "a needs 'b', which doesn't exist"),
    ("[targets.a]\nrun = ['x']\noutput = 'a'\nneeds = ['a']", "a circle: a needs a"),
])
def test_mistakes_are_found_before_anything_runs(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load(tmp_path, text)
```

```text
# tests/test_runner.py
import asyncio

import pytest

from minibuild.cache import Cache
from minibuild.config import Target
from minibuild.runner import Builder


@pytest.fixture
def build(tmp_path):
    """Builds with a fake command: it writes the output, or fails if the command is 'fail'."""
    (tmp_path / "in.txt").write_text("1")

    def run(*targets, workers=4, seconds=5):
        ran, active, most = [], 0, 0

        async def execute(command, folder):
            nonlocal active, most
            active += 1
            most = max(most, active)
            try:
                await asyncio.sleep(60 if command[0] == "hang" else 0.01)
            finally:
                active -= 1
            if command[0] == "fail":
                return 1
            ran.append(command[1])
            (folder / command[1]).write_text("done")
            return 0

        by_name = {t.name: t for t in targets}
        builder = Builder(tmp_path, by_name, Cache(tmp_path / "cache.json"), workers, seconds, execute)
        ok = asyncio.run(builder.build_all())
        return ok, builder.states, ran, most

    return run


def target(name, *needs, command="write", inputs=()):
    return Target(name, (command, name + ".out"), name + ".out", tuple(inputs), needs)


def test_the_second_build_does_nothing(build):
    targets = [target("a"), target("b", "a")]
    assert build(*targets)[:3] == (True, {"a": "built", "b": "built"}, ["a.out", "b.out"])
    assert build(*targets)[:3] == (True, {"a": "unchanged", "b": "unchanged"}, [])


def test_a_changed_input_rebuilds_what_depends_on_it(build, tmp_path):
    targets = [target("a", inputs=["in.txt"]), target("b", "a"), target("other")]
    build(*targets)
    (tmp_path / "in.txt").write_text("2")
    assert build(*targets)[1] == {"a": "built", "b": "built", "other": "unchanged"}


def test_a_deleted_output_is_built_again(build, tmp_path):
    build(target("a"))
    (tmp_path / "a.out").unlink()
    assert build(target("a"))[1] == {"a": "built"}


def test_a_failure_skips_what_depends_on_it_and_nothing_else(build):
    ok, states, _, _ = build(target("a", command="fail"), target("b", "a"), target("c", "b"), target("d"))
    assert not ok
    assert states == {"a": "failed", "b": "skipped", "c": "skipped", "d": "built"}


def test_a_missing_input_and_a_timeout_are_failures(build):
    states = build(target("a", inputs=["nope"]), target("b", command="hang"), target("c"), seconds=0.1)[1]
    assert states == {"a": "failed", "b": "failed", "c": "built"}


def test_never_more_than_the_allowed_number_at_once(build):
    assert build(*[target(f"t{i}") for i in range(9)], workers=3)[3] == 3
```

```text
# tests/test_status.py
import json
import urllib.request

from minibuild.status import respond, status_page


def test_names_are_only_text_on_the_page():
    status, kind, body = respond("/", {"<b>": "running"})
    assert status == 200 and kind.startswith("text/html")
    assert b"&lt;b&gt;" in body and b"<b>" not in body


def test_unknown_page():
    assert respond("/../secret", {})[0] == 404


def test_the_real_server_shows_changes():
    states = {"a": "waiting"}
    with status_page(states, port=0) as address:
        states["a"] = "built"
        with urllib.request.urlopen(address + "status.json", timeout=5) as response:
            assert json.load(response) == {"a": "built"}
```

```text
# tests/test_cli.py
import json
import sys

from minibuild.cli import main


def test_a_real_build(tmp_path, capsys):
    copy = "import shutil, sys; shutil.copy(sys.argv[1], sys.argv[2])"
    (tmp_path / "a.txt").write_text("hello")
    (tmp_path / "build.toml").write_text(f"""
        [targets.copy]
        run = {json.dumps([sys.executable, "-c", copy, "a.txt", "b.txt"])}
        inputs = ["a.txt"]
        output = "b.txt"
    """)
    words = ["--file", str(tmp_path / "build.toml"), "--status", "0"]
    assert main(words) == 0
    assert (tmp_path / "b.txt").read_text() == "hello"
    assert main(words) == 0
    assert capsys.readouterr().out == "1 built\n1 unchanged\n"


def test_a_missing_file(tmp_path, capsys):
    assert main(["--file", str(tmp_path / "build.toml")]) == 1
    assert capsys.readouterr().err.startswith("minibuild: ")
```

For the automated check, take `.github/workflows/check.yml` from the log analyzer. It fits without a change.

```sh
git init -b main
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
mypy
pytest
```

pytest should say `19 passed`. Then write a `build.toml` for something you really do, such as making smaller copies of your pictures, and try `minibuild --status 8000`. Open the address it prints.

**What's missing?** Every tool has limits, and you should know those of yours:

- It doesn't notice a file that a command reads but `inputs` doesn't list.
- Two builds in the same folder at the same time would overwrite each other's cache.
- The output of the commands is mixed on the screen.

Choose one of them, and do it like a professional: describe the problem in a sentence, write a test that shows it, repair it, and let someone else read the change.

**You've reached the end.** You began with the area of a wall. Now you can read a stranger's code, find out why it's wrong or slow, and build a program that others can install. What comes next depends on you: a web framework such as FastAPI, a database such as PostgreSQL, or an open source project whose tool you use. Look there for issues marked *good first issue*.
