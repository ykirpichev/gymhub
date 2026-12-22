---
id: cpp
title: Modern C++
publish: upload
langs: cpp
gpu: false
order: 2.4
---

Learn C++ from the first line of code to modern, advanced C++. Start with compiling a program, types, control flow, functions and strings. Then pointers and classes, the standard containers and algorithms, data structures and advanced algorithms (graphs, union-find, Fenwick trees, Dijkstra, topological sort, dynamic programming), ownership and move semantics, inheritance and variants, templates and concepts, exceptions, threads and modern concurrency (futures, thread pools, semaphores, coroutines), and what C++14, 17, 20, 23 and 26 changed. Along the way you build with CMake, write tests and use a debugger. Two chapters are projects: a key-value store that survives crashes, and a limit order book. Every lab comes right after a short lesson built around a program you can compile and run, and labs are graded on real inputs, including large ones that only efficient code passes.

The board compiles labs as C++20 with g++. Lessons on C++23 and C++26 include local experiments for newer toolchains.

- [cppreference](https://en.cppreference.com/w/cpp): The reference for the language and every standard library header.
- [cppreference compiler support](https://en.cppreference.com/w/cpp/compiler_support): When each feature arrived and which compilers implement it.
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines): Resource management (R), functions (F), concurrency (CP).
- [Feature-test macros](https://en.cppreference.com/w/cpp/feature_test): Detect a feature instead of a version number.
- [FIX Trading Community standards](https://www.fixtrading.org/standards/): The message format behind the parsing lab.

# 1 · First programs
Compile and run programs that calculate, make decisions and work through lists and text.

## Your first C++ program
id: cpp_program
minutes: 10
summary: Compile and run a program, read its structure and learn which tool finds which mistake.
concepts: g++, main, #include, iostream, functions, assert, compiler warnings

**Goal:** compile and run a C++ program, and know what to read when it fails. You need a terminal and some experience in any programming language.

In Python or JavaScript you hand your source file to another program, which runs it. In C++ you first translate the source into an **executable**, a file of machine instructions that the computer runs directly. The translator is the **compiler**. It checks the whole program before any of it runs, so many mistakes, such as a misspelled name or a value of the wrong kind, never reach your users.

<figure class="diagram">
<svg role="img" aria-label="The compiler turns hello.cpp into the executable hello, which prints output when it runs" viewBox="0 0 480 92" width="480" style="max-width:100%" text-anchor="middle">
<rect x="4" y="14" width="112" height="46" rx="7" class="d-a"/>
<text x="60" y="34" class="d-text d-bold">hello.cpp</text>
<text x="60" y="51" class="d-muted">source you write</text>
<path class="d-line" d="M120 37L176 37" marker-end="url(#d-arrow)"/>
<text x="148" y="29" class="d-text">g++</text>
<rect x="184" y="14" width="112" height="46" rx="7" class="d-b"/>
<text x="240" y="34" class="d-text d-bold">hello</text>
<text x="240" y="51" class="d-muted">executable</text>
<path class="d-line" d="M300 37L356 37" marker-end="url(#d-arrow)"/>
<text x="328" y="29" class="d-text">./hello</text>
<rect x="364" y="14" width="112" height="46" rx="7" class="d-c"/>
<text x="420" y="34" class="d-text d-bold">Hello</text>
<text x="420" y="51" class="d-muted">output</text>
<text x="148" y="82" class="d-muted">finds errors in the code</text>
<text x="328" y="82" class="d-muted">finds errors in the run</text>
</svg>
<figcaption>Compile once, then run the executable as often as you like.</figcaption>
</figure>

### Set up a compiler

| System | Install |
|---|---|
| Linux (Debian, Ubuntu) | `sudo apt install g++` |
| macOS | `xcode-select --install`, which provides Clang. Its `g++` command accepts the flags used here. |
| Windows | Install WSL and follow the Linux row, or use MSYS2. |

Check it with `g++ --version`. This course needs GCC 11 or newer, or Clang 14 or newer.

### The smallest useful program

Save this as `hello.cpp`:

```cpp
#include <iostream>

int main() {
    std::cout << "Hello\n";
}
```

Compile it, then run it:

```sh
g++ -std=c++20 hello.cpp -o hello
./hello
```

It prints `Hello`. Each part has one job:

| Part | What it does | Common mistake |
|---|---|---|
| `#include <iostream>` | Makes the standard input and output tools available | Leaving it out, so `std::cout` is unknown |
| `int main() { }` | The function where the program starts | Naming it `Main`: C++ distinguishes upper and lower case |
| `std::cout << x` | Writes `x` to the terminal. `std::` marks a name from the standard library. | Writing `>>`, which is for reading input |
| `"Hello\n"` | Text in double quotes. `\n` starts a new line. | Using single quotes, which hold one character |
| `;` | Ends a statement | Leaving it out: the error often points at the *next* line |

### Add a function and a check

A **function** gives a name to a piece of work. In C++ you state the type of every input and of the result:

```cpp
int area(int width, int height) {
    return width * height;
}
```

Read it as: `area` takes two whole numbers, `width` and `height`, and returns a whole number. `int` is the type of everyday whole numbers. A function must appear in the file before the code that calls it.

`assert(condition)` states something that must be true. If it is false, the program stops and prints the line. The lessons use it to show facts you can check by running them. `//` starts a comment, which the compiler ignores.

```cpp
#include <cassert>
#include <iostream>

int area(int width, int height) {
    return width * height;
}

int main() {
    int w = 6;
    int h = 4;
    int result = area(w, h);
    assert(result == 24);   // stops here if the area is wrong
    std::cout << w << " by " << h << " = " << result << '\n';
}
```

This program prints `6 by 4 = 24`.

### Let the tools find mistakes

Compile your own programs with this longer command:

```sh
g++ -std=c++20 -Wall -Wextra -g -fsanitize=address,undefined hello.cpp -o hello
```

| Flag | What it adds |
|---|---|
| `-std=c++20` | Uses the 2020 version of the language, as the labs do |
| `-Wall -Wextra` | Warns about code that is allowed but probably wrong |
| `-g` | Records line numbers, so error reports can name them |
| `-fsanitize=...` | Adds checks while the program runs, such as reading outside a list. These checks are called **sanitizers**. |

For a program you release, replace the last two with `-O2`, which makes it faster.

### Practice

Make each change to the program above, compile it again, find the line number in the report, then undo the change.

| Change | Found by | The report contains |
|---|---|---|
| Delete the `;` after `int h = 4` | the compiler | `expected ',' or ';'`, or `expected ';'` from Clang |
| Add `int spare = 1;` inside `main` | a warning | `unused variable 'spare'` |
| Return `width + height` | `assert`, when it runs | ``Assertion `result == 24' failed`` |

When there are many compiler errors, fix the first one and compile again. Later errors often follow from it.

In the labs you write only the function the task asks for, named `solve`. The grader supplies `main`, compiles your code as C++20 and calls `solve` with each test case.

**Further reading:** [GCC warning options](https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html)

## Variables and types
id: cpp_variables
minutes: 9
summary: Choose a type by the values it must hold, initialize it, and mark what never changes.
concepts: int, std::int64_t, double, bool, char, auto, const, constexpr

**Goal:** choose the right type for a value and declare a variable safely. You need the previous lesson.

A video site counts views in an `int`. The largest `int` is 2,147,483,647, so the next view doesn't fit and the count can no longer be trusted. In Python an integer grows as needed. In C++ every variable has a fixed type, and the type decides which values fit. So the first question is always: how large can this value get?

### The types you will use most

| Write | Holds | Use it for | Common mistake |
|---|---|---|---|
| `int retries = 3;` | About ±2.1 billion | Everyday whole numbers | Counting something that can pass 2 billion |
| `std::int64_t views = 0;` | About ±9.2 × 10¹⁸ | Large counts, milliseconds, money in cents | Leaving out `#include <cstdint>` |
| `std::size_t length = 12;` | Zero and up | Sizes and positions | Subtracting below zero, which gives a huge number |
| `double ratio = 0.25;` | About 15 significant digits | Measurements and averages | Storing money, or comparing with `==` |
| `bool ready = false;` | `true` or `false` | Conditions | Writing `=` where `==` was meant |
| `char grade = 'A';` | One byte | One ASCII character | Expecting it to hold any Unicode character |

The first word is the type, followed by the name of the variable and its first value. You will also see `long long`. It holds at least the same range as `std::int64_t`, and the labs use it for large numbers. The sizes above are for common 64-bit systems.

<figure class="diagram">
<svg role="img" aria-label="Memory used: char 1 byte, int 4 bytes, std::int64_t and double 8 bytes" viewBox="0 0 480 122" width="480" style="max-width:100%">
<text x="118" y="26" class="d-text" text-anchor="end">char</text>
<rect x="130" y="10" width="26" height="24" rx="3" class="d-a"/>
<text x="350" y="26" class="d-muted">1 byte</text>
<text x="118" y="64" class="d-text" text-anchor="end">int</text>
<rect x="130" y="48" width="26" height="24" rx="3" class="d-b"/><rect x="156" y="48" width="26" height="24" rx="3" class="d-b"/><rect x="182" y="48" width="26" height="24" rx="3" class="d-b"/><rect x="208" y="48" width="26" height="24" rx="3" class="d-b"/>
<text x="350" y="64" class="d-muted">4 bytes</text>
<text x="118" y="102" class="d-text" text-anchor="end">int64_t, double</text>
<rect x="130" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="156" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="182" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="208" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="234" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="260" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="286" y="86" width="26" height="24" rx="3" class="d-c"/><rect x="312" y="86" width="26" height="24" rx="3" class="d-c"/>
<text x="350" y="102" class="d-muted">8 bytes</text>
</svg>
<figcaption>A type fixes how much memory a variable takes, and so which values fit in it.</figcaption>
</figure>

### Give every variable a value

`int total;` inside a function creates a variable without a value. Reading it is a bug: you may get anything. Always write the first value where you declare the variable. This is called **initialization**.

| Write | Meaning | When to use it |
|---|---|---|
| `int n = 3;` | `n` starts at 3 | The usual form |
| `int n{3};` | The same, but a value that doesn't fit is an error | When you want that check: `int n{2.5};` doesn't compile |
| `auto ratio = 0.25;` | The compiler takes the type from the value on the right, here `double` | When the type is long or obvious from the right side |
| `const int limit = 100;` | `limit` can't change afterwards | Every variable that you don't intend to change |
| `constexpr int kib = 1024;` | Also known while compiling | Fixed constants |

`auto` doesn't make the variable flexible. Its type is still fixed, only not written out.

### Floating point is approximate

A `double` stores numbers in binary, and 0.1 has no exact binary form, just as ⅓ has no exact decimal form. So `0.1 + 0.2 == 0.3` is false. Compare with a small tolerance instead, and keep money as a whole number of cents.

### The complete program

```cpp
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>

int main() {
    std::int64_t views = 2'147'483'647;   // ' separates digits and has no effect
    ++views;                              // add one: this would not fit in an int
    assert(views == 2'147'483'648);

    const double price = 0.1 + 0.2;
    assert(price != 0.3);
    assert(std::abs(price - 0.3) < 1e-9); // close enough: the gap is below 0.000000001

    constexpr int kib = 1024;
    auto cache = 8 * kib;                 // int, because both factors are int
    bool large = cache > 4000;
    char unit = 'B';

    std::cout << views << ' ' << cache << unit << ' ' << large << '\n';
}
```

This program prints `2147483648 8192B 1`. A `bool` is written as `1` or `0`.

### Practice

1. Change `kib` after its declaration with `kib = 1000;`. The compiler refuses, because `kib` is constant. Undo it.
2. Change `views` to `int views{2'147'483'648};`. The compiler reports that the value doesn't fit. Write the same line with `=` instead of braces. Now it compiles, GCC doesn't even warn with the flags above, and the `assert` on the next lines finds a wrong value.

**Further reading:** [Fundamental types](https://en.cppreference.com/w/cpp/language/types), [Always initialize an object](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Res-always)

## Arithmetic, overflow and conversions
id: cpp_arithmetic
minutes: 9
summary: Integer division and remainder, results that don't fit, and converting between types.
concepts: integer division, remainder, overflow, static_cast, unsigned, std::pair

**Goal:** calculate with whole numbers without losing a fraction or running out of range. You need the types from the previous lesson.

A search page shows 3 results at a time. How many pages do 10 results need? `10 / 3` in C++ is `3`, not 3.33, and the tenth result has nowhere to go. Dividing two whole numbers drops the fraction. The **remainder** operator `%` tells you what was left over.

<figure class="diagram">
<svg role="img" aria-label="Ten results split into three full pages of three, with one left over" viewBox="0 0 480 82" width="480" style="max-width:100%" text-anchor="middle">
<rect x="20" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="50" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="80" y="12" width="28" height="28" rx="3" class="d-a"/>
<rect x="140" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="170" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="200" y="12" width="28" height="28" rx="3" class="d-a"/>
<rect x="260" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="290" y="12" width="28" height="28" rx="3" class="d-a"/><rect x="320" y="12" width="28" height="28" rx="3" class="d-a"/>
<rect x="390" y="12" width="28" height="28" rx="3" class="d-c"/>
<text x="184" y="66" class="d-text">10 / 3 = 3 full pages</text>
<text x="404" y="66" class="d-text">10 % 3 = 1 left over</text>
</svg>
<figcaption>Division counts the full groups. The remainder is what doesn't fill a group.</figcaption>
</figure>

### Operators

| Write | Meaning | Example | Watch for |
|---|---|---|---|
| `a + b`, `a - b`, `a * b` | Add, subtract, multiply | `6 * 4` is 24 | A result too large for the type |
| `a / b` | Divide. Two whole numbers give a whole number. | `7 / 2` is 3, `-7 / 2` is -3 | A lost fraction, or division by zero |
| `a % b` | Remainder of whole numbers | `7 % 2` is 1, `-7 % 2` is -1 | A negative `a` gives a negative or zero result |
| `a += b` | Short for `a = a + b`. Also `-=`, `*=`, `/=`, `%=`. | `count += 3;` | |
| `++a`, `--a` | Add or subtract one | `++count;` | |

`*`, `/` and `%` are done before `+` and `-`. Use parentheses when a reader might have to think about it.

### Results that don't fit

When a calculation produces a value outside the range of its type, it **overflows**. What happens next depends on the type:

| Type | On overflow | Example |
|---|---|---|
| `int`, `std::int64_t`, `long long` | **Undefined behavior**: the language promises nothing. You may see a wrong number, or the compiler may remove code that relied on the result. | Adding 1 to the largest `int` |
| `std::size_t` and other `unsigned` types | Wraps around to the other end of the range | `0 - 1` becomes 18,446,744,073,709,551,615 |

The compiler decides the type of a calculation from its operands, not from where you store the result. This line overflows before the value ever reaches `total`:

```cpp
int a = 2'000'000'000;
long long total = a + a;                          // wrong: adds two ints
```

Convert one operand first. `static_cast<T>(x)` gives the value of `x` as type `T`:

```cpp
long long total = static_cast<long long>(a) + a;  // right: adds two long longs
```

### Conversions

| Situation | What C++ does | What to write |
|---|---|---|
| `int` with `double` | Uses `double` | `static_cast<double>(sum) / count` keeps the fraction |
| `double` to `int` | Drops the fraction: 2.9 becomes 2 | `static_cast<int>(x)`, so readers see it is intended |
| `int` with `std::size_t` | Turns the `int` into an unsigned value, so -1 becomes huge | Keep both sides the same type. `-Wall -Wextra` warns about comparisons. |

### Return two values

A function returns one value. To return two numbers together, use `std::pair` from `<utility>`. Braces build the pair, and `.first` and `.second` read it.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <utility>

// Splits minutes into whole hours and the minutes left over.
std::pair<int, int> hours_and_minutes(int minutes) {
    return {minutes / 60, minutes % 60};
}

int main() {
    std::pair<int, int> t = hours_and_minutes(135);
    assert(t.first == 2);
    assert(t.second == 15);

    int sum = 7, count = 2;
    assert(sum / count == 3);                        // the fraction is lost
    assert(static_cast<double>(sum) / count == 3.5); // converted before dividing

    int a = 2'000'000'000;
    long long total = static_cast<long long>(a) + a;
    assert(total == 4'000'000'000);

    std::cout << t.first << "h " << t.second << "m\n";
}
```

This program prints `2h 15m`.

### Practice

1. Change `total` to `long long total = a + a;` and compile with the sanitizer flags from the first lesson. The run reports `signed integer overflow` with the line number. Undo it.
2. Write `int round_up_to_hour(int minutes)`, which returns the number of hours needed to cover the minutes. Check it with `assert(round_up_to_hour(60) == 1);` and `assert(round_up_to_hour(61) == 2);`. The next lab needs the same idea.

**Further reading:** [Arithmetic operators](https://en.cppreference.com/w/cpp/language/operator_arithmetic), [Don't mix signed and unsigned arithmetic](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Res-mix)

## Count result pages
id: page_count
difficulty: easy
minutes: 8
concepts: integer division, remainder, overflow, std::pair

A search API returns `total` results, `per_page` at a time (`per_page ≥ 1`, `total ≥ 0`). Return the number of pages and how many results the last page holds, as `{pages, last}`. With no results there are no pages: `{0, 0}`.

`(10, 3)` gives `{4, 1}`. `(9, 3)` gives `{3, 3}`. `(0, 20)` gives `{0, 0}`.

`total` can be the largest `long long`, 9,223,372,036,854,775,807. Its name in C++ is `LLONG_MAX`.

### Hints
- `total / per_page` counts full pages and `total % per_page` is what is left over.
- The usual `(total + per_page - 1) / per_page` overflows when `total` is near `LLONG_MAX`. Add one page only when the remainder isn't zero.

### Starter
```cpp
#include <utility>

std::pair<long long, long long> solve(long long total, long long per_page) {
    return {0, 0};
}
```

### Solution
```cpp
#include <utility>

std::pair<long long, long long> solve(long long total, long long per_page) {
    long long full = total / per_page;
    long long rest = total % per_page;
    if (rest == 0) return {full, total == 0 ? 0 : per_page};
    return {full + 1, rest};
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(total, per_page):
    if total == 0:
        return [0, 0]
    full, rest = divmod(total, per_page)
    return [full, per_page] if rest == 0 else [full + 1, rest]

CASES = [
        [10, 3],
        [9, 3],
        [0, 20],
        [1, 1],
        [1, 50],
        [50, 50],
        [51, 50],
        [9223372036854775807, 2],
        [9223372036854775807, 9223372036854775807],
        [9223372036854775806, 9223372036854775807],
]


def cases():
    return [dict(zip(['total', 'per_page'], c)) for c in CASES]


def build():
    return Problem(slug='page_count', title='Count result pages', difficulty='easy',
                   summary='integer division, remainder, overflow, std::pair', params=['total', 'per_page'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto total = gym::as<long long>(args[0]);
        auto per_page = gym::as<long long>(args[1]);
        return gym::timed([&] { return solve(total, per_page); });
    });
}
```

### Editorial
Division and remainder split `total` exactly, with no rounding and no intermediate value larger than `total`. The rounding-up formula `(total + per_page - 1) / per_page` is correct in math and wrong in `long long`: for `total = LLONG_MAX` the sum overflows, which is undefined behavior for signed integers. A full last page is the case people get wrong: a remainder of 0 means the last page is full, unless there are no results at all.

## Make decisions
id: cpp_control
minutes: 8
summary: Choose what runs with if, switch and the conditional operator, and combine conditions safely.
concepts: if, else, switch, conditional operator, logical operators, scope

**Goal:** choose between actions with clear, complete conditions. You need functions and types from the previous lessons.

A program that calls a web server gets a status code with every response: 200 means success, 404 means the page doesn't exist and 503 means the server is too busy. The program must do something different in each case. A missed case is a common cause of outages, for example a client that keeps retrying a request that can never succeed.

### Conditions

A condition is an expression that is `true` or `false`.

| Write | True when | Common mistake |
|---|---|---|
| `a == b`, `a != b` | They are equal, or not equal | `if (a = 5)` stores 5 in `a` and is always true. `-Wall` warns. |
| `a < b`, `a <= b`, `a > b`, `a >= b` | They are in that order | `0 < x < 10` doesn't test a range. Write `0 < x && x < 10`. |
| `p && q` | Both are true. `q` is skipped if `p` is false. | Putting the safety check second: write `n != 0 && total / n > 5` |
| `p \|\| q` | At least one is true. `q` is skipped if `p` is true. | `x == 1 \|\| 2` is always true. Write `x == 1 \|\| x == 2`. |
| `!p` | `p` is false | `!x == 5` negates `x` first. Write `x != 5`. |

### Three ways to choose

| Form | Use it for | Watch for |
|---|---|---|
| `if (c) { } else if (d) { } else { }` | Ranges and combined conditions | Order matters: the first true condition wins |
| `switch (x) { case 1: ... default: ... }` | One whole number or character compared with fixed values | Without `break` or `return`, the next `case` runs too |
| `c ? a : b` | Choosing between two values in an expression | Nested ones are hard to read |

In this `if`, the second test doesn't repeat `score < 90`. The program reaches it only when the first test failed:

```cpp
if (score >= 90) {
    return "high";
} else if (score >= 50) {
    return "medium";
}
return "low";
```

In a `switch`, several labels can share one action:

```cpp
switch (day) {      // 0 is Monday, 6 is Sunday
    case 5:
    case 6:
        return 0;   // both days
    default:
        return 8;   // every other value
}
```

Running from one `case` into the next is called **fallthrough**. It is useful between stacked labels like `case 5:` and `case 6:`, and usually a bug after a statement.

### Where a variable exists

A variable declared inside `{ }` exists only until the closing brace. That region is its **scope**. Declare a variable in the smallest scope that needs it, so nothing else can change it by accident.

### The complete program

The functions return text, which has the type `std::string` from `<string>`. A later lesson in this chapter looks inside strings.

```cpp
#include <cassert>
#include <iostream>
#include <string>

std::string level(int score) {
    if (score >= 90) {
        return "high";
    } else if (score >= 50) {
        return "medium";
    }
    return "low";
}

int opening_hours(int day) {    // 0 is Monday, 6 is Sunday
    switch (day) {
        case 5:
        case 6:
            return 0;
        case 4:
            return 6;           // Friday closes early
        default:
            return 8;
    }
}

int main() {
    assert(level(90) == "high");
    assert(level(89) == "medium");
    assert(level(49) == "low");
    assert(opening_hours(4) == 6);
    assert(opening_hours(6) == 0);

    int day = 2;
    bool open = opening_hours(day) > 0;
    std::cout << level(75) << ", " << (open ? "open" : "closed") << '\n';
}
```

This program prints `medium, open`. The checks use 90, 89 and 49, the values next to each limit, because that is where mistakes with `>` and `>=` show up.

### Practice

1. `opening_hours(9)` returns 8, although there is no day 9. Return -1 for any day outside 0 to 6, and add an `assert` for -1, 7 and 9.
2. Delete `return 6;`. Compile with `-Wall -Wextra`. The program still builds, and Friday now runs into the `default` case, so the `assert` for day 4 fails. Undo it.

**Further reading:** [`if`](https://en.cppreference.com/w/cpp/language/if), [`switch`](https://en.cppreference.com/w/cpp/language/switch)

## Decide what to do with an HTTP status
id: status_class
difficulty: easy
minutes: 10
concepts: switch, if, integer division, std::string

An HTTP client looks at the status code of each response and decides what to do next. Return:

- `"ok"` for 200–299.
- `"follow"` for the redirects 301, 302, 303, 307 and 308. Any other 3xx is `"fail"`.
- `"retry"` for 408, 429, 500, 502, 503 and 504.
- `"fail"` for every other 4xx and 5xx.
- `"wait"` for 100–199.
- `"invalid"` for anything outside 100–599.

### Hints
- Check the range first, then `switch (code / 100)` picks the class.
- Inside a class, a nested `switch (code)` with stacked `case 301: case 302: ...` labels lists the special codes.

### Starter
```cpp
#include <string>

std::string solve(int code) {
    return "invalid";
}
```

### Solution
```cpp
#include <string>

std::string solve(int code) {
    if (code < 100 || code > 599) return "invalid";
    switch (code) {
        case 301: case 302: case 303: case 307: case 308:
            return "follow";
        case 408: case 429: case 500: case 502: case 503: case 504:
            return "retry";
    }
    switch (code / 100) {
        case 1: return "wait";
        case 2: return "ok";
        default: return "fail";
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(code):
    if not 100 <= code <= 599:
        return "invalid"
    if code in (301, 302, 303, 307, 308):
        return "follow"
    if code in (408, 429, 500, 502, 503, 504):
        return "retry"
    return {1: "wait", 2: "ok"}.get(code // 100, "fail")

CASES = [[c] for c in [200, 204, 299, 301, 302, 303, 304, 305, 307, 308, 400, 404, 408, 429, 500, 501, 502, 503, 504,
                       505, 599, 100, 101, 199, 99, 600, 0, -200, 1000]]


def cases():
    return [dict(zip(['code'], c)) for c in CASES]


def build():
    return Problem(slug='status_class', title='Decide what to do with an HTTP status', difficulty='easy',
                   summary='switch, if, integer division, std::string', params=['code'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto code = gym::as<int>(args[0]);
        return gym::timed([&] { return solve(code); });
    });
}
```

### Editorial
Validate the range before anything else: `-200 / 100` is `-2` and `600 / 100` is `6`, which a class switch would treat as some class or the `default`. Special codes are checked before the class so they win over it; a `switch` with stacked labels says "any of these" without a chain of `||`. 304 (Not Modified) is a 3xx that isn't a redirect to follow, and 501 (Not Implemented) won't succeed on retry.

## Lists and loops
id: cpp_loops
minutes: 10
summary: Store many values in a std::vector and visit them with range-for, for and while.
concepts: std::vector, range-for, for, while, break, continue, index

**Goal:** go through a list of values and stop or skip where needed. You need conditions from the previous lesson and `std::size_t` from the lesson on types.

A server records how many milliseconds each request took: 12, 250, 31, 900, 45. How many were slow? You don't want a variable per request, and tomorrow there will be more of them. You need one variable that holds the whole list, and a way to repeat a step for each value.

### `std::vector`: a list that can grow

`std::vector<int>` from `<vector>` holds any number of `int` values, stored next to each other. Every element has the type named between `<` and `>`.

<figure class="diagram">
<svg role="img" aria-label="A vector of five values at positions 0 to 4; size is 5 and position 5 is outside" viewBox="0 0 480 98" width="480" style="max-width:100%" text-anchor="middle">
<text x="40" y="22" class="d-muted">index</text><text x="40" y="54" class="d-muted">value</text>
<text x="110" y="22" class="d-muted">0</text><text x="170" y="22" class="d-muted">1</text><text x="230" y="22" class="d-muted">2</text><text x="290" y="22" class="d-muted">3</text><text x="350" y="22" class="d-muted">4</text><text x="420" y="22" class="d-muted">5</text>
<rect x="80" y="32" width="60" height="34" class="d-a"/><rect x="140" y="32" width="60" height="34" class="d-a"/><rect x="200" y="32" width="60" height="34" class="d-a"/><rect x="260" y="32" width="60" height="34" class="d-a"/><rect x="320" y="32" width="60" height="34" class="d-a"/>
<text x="110" y="54" class="d-text">12</text><text x="170" y="54" class="d-text">250</text><text x="230" y="54" class="d-text">31</text><text x="290" y="54" class="d-text">900</text><text x="350" y="54" class="d-text">45</text>
<rect x="390" y="32" width="60" height="34" class="d-box" stroke-dasharray="4 3"/><text x="420" y="54" class="d-muted">outside</text>
<text x="230" y="88" class="d-text">size() is 5, so the last index is size() - 1 = 4</text>
</svg>
<figcaption>Positions start at 0. Reading index 5 of this vector is a bug.</figcaption>
</figure>

| Write | Meaning | Common mistake |
|---|---|---|
| `std::vector<int> v{12, 250};` | A vector with two values | `std::vector<int> v(12, 250);` holds twelve values, all 250 |
| `v.size()` | The number of elements, as a `std::size_t` | `v.size() - 1` is huge when `v` is empty |
| `v.empty()` | `true` if there are no elements | |
| `v[i]` | The element at index `i` | Nothing checks `i`. Going outside is undefined behavior. |
| `v.push_back(x);` | Adds `x` at the end | |

### Choose a loop

| Form | Use it when | Watch for |
|---|---|---|
| `for (int x : v) { }` | You need each value. This is a **range-for**. | `x` is a copy, so changing it doesn't change `v` |
| `for (std::size_t i = 0; i < v.size(); ++i) { }` | You also need the position | `i <= v.size()` goes one too far |
| `while (condition) { }` | You don't know the number of steps | Something in the body must make the condition false |
| `do { } while (condition);` | The body must run at least once | Rarely needed |

The `for` header has three parts: a start, a condition tested before each round, and a step done after each round. Start with a range-for, and use the index only when you need it.

`break;` leaves the loop. `continue;` skips to the next round.

### The complete program

`const std::vector<int>& v` in the function below lets it read the caller's vector without copying it. Labs often declare inputs this way. Chapter 2 explains the `&`.

```cpp
#include <cassert>
#include <iostream>
#include <vector>

int count_slow(const std::vector<int>& v, int limit) {
    int slow = 0;
    for (int ms : v) {
        if (ms > limit) ++slow;
    }
    return slow;
}

// Index of the first value above the limit, or -1 if there is none.
int first_slow(const std::vector<int>& v, int limit) {
    for (std::size_t i = 0; i < v.size(); ++i) {
        if (v[i] > limit) return static_cast<int>(i);
    }
    return -1;
}

int main() {
    std::vector<int> latencies{12, 250, 31, 900};
    latencies.push_back(45);
    assert(latencies.size() == 5);

    assert(count_slow(latencies, 100) == 2);
    assert(first_slow(latencies, 100) == 1);
    assert(first_slow(latencies, 1000) == -1);
    assert(count_slow({}, 100) == 0);   // an empty vector: the body never runs

    int size = 1000, halvings = 0;
    while (size > 1) {
        size /= 2;
        ++halvings;
    }
    std::cout << count_slow(latencies, 100) << " slow, " << halvings << " halvings\n";
}
```

This program prints `2 slow, 9 halvings`.

### Practice

1. Write `int slowest(const std::vector<int>& v)`, which returns the largest value, or -1 for an empty vector. Check it with the list above, a list of one value and an empty list.
2. In `first_slow`, change `<` to `<=`. The check with the limit 1000 now reads index 5, which is outside, and yet the program may still pass, even with the sanitizers: a vector often reserves spare memory for growth, and index 5 falls in it. With GCC, add the flag `-D_GLIBCXX_ASSERTIONS`, which compares every index with the size. The run now stops with `__n < this->size()`. Undo the change and keep the flag for your own tests.

**Further reading:** [`std::vector`](https://en.cppreference.com/w/cpp/container/vector), [Prefer a range-for when there is a choice](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Res-for-range)

## Characters and digits
id: cpp_chars
minutes: 8
summary: Read a string character by character, turn digits into numbers and walk from the right.
concepts: std::string, char, <cctype>, digit arithmetic, reverse loop

**Goal:** check and convert text one character at a time, from either end. You need loops and indexes from the previous lesson.

A form asks for a phone number and people type `+1 (555) 010-9999`. Before you can store it or calculate with it, you have to pick out the digits. The digits are also still characters: `'7'` is a symbol, not the number 7.

### A string is a list of characters

`std::string` from `<string>` works much like a vector of `char`.

| Write | Meaning | Common mistake |
|---|---|---|
| `std::string s = "tea";` | Text with three characters | `'tea'` in single quotes isn't a string |
| `s.size()`, `s.empty()` | Length, and whether it is zero | `size()` counts bytes: `"é"` in UTF-8 has size 2 |
| `s[i]` | The character at index `i` | Reading past the end |
| `s += c;` | Adds a character or a string at the end | `s += 7` adds the character with code 7, not `"7"` |
| `for (char c : s) { }` | Visits each character | |

### A character is a small number

The computer stores each character as a number, its **code**. In ASCII, `'0'` is 48, `'1'` is 49 and so on up to `'9'`, which is 57. The digits follow each other, so subtracting `'0'` gives the value: `'7' - '0'` is `55 - 48`, which is 7.

| You want | Write | Watch for |
|---|---|---|
| The value of a digit | `c - '0'` | Check first that `c` is a digit |
| Is it a digit? | `c >= '0' && c <= '9'` | Comparing with `0` and `9`, the numbers |
| Is it a letter or a space? | `std::isalpha(...)`, `std::isspace(...)` from `<cctype>` | The argument must be converted, as below |

The `<cctype>` functions accept only codes from 0 up, plus one special value. A `char` above 127, such as part of `é`, can be negative, and then the call is undefined behavior. Convert it first: `std::isalpha(static_cast<unsigned char>(c))`.

### Walk from the right

Some rules count from the last character. The obvious loop never ends:

```cpp
for (std::size_t i = s.size() - 1; i >= 0; --i)   // wrong
```

`std::size_t` has no negative values, so `i >= 0` is always true, and after 0 comes a huge index. Count a distance from the right end instead:

<figure class="diagram">
<svg role="img" aria-label="The string 5047 with indexes 0 to 3 from the left and distances 3 to 0 from the right" viewBox="0 0 480 104" width="480" style="max-width:100%" text-anchor="middle">
<text x="80" y="22" class="d-muted">index i</text><text x="80" y="54" class="d-muted">s[i]</text><text x="80" y="88" class="d-muted">from the right</text>
<text x="180" y="22" class="d-muted">0</text><text x="240" y="22" class="d-muted">1</text><text x="300" y="22" class="d-muted">2</text><text x="360" y="22" class="d-muted">3</text>
<rect x="150" y="32" width="60" height="34" class="d-a"/><rect x="210" y="32" width="60" height="34" class="d-a"/><rect x="270" y="32" width="60" height="34" class="d-a"/><rect x="330" y="32" width="60" height="34" class="d-c"/>
<text x="180" y="54" class="d-text">'5'</text><text x="240" y="54" class="d-text">'0'</text><text x="300" y="54" class="d-text">'4'</text><text x="360" y="54" class="d-text">'7'</text>
<text x="180" y="88" class="d-text">3</text><text x="240" y="88" class="d-text">2</text><text x="300" y="88" class="d-text">1</text><text x="360" y="88" class="d-text d-bold">0</text>
</svg>
<figcaption>The character at distance <code>pos</code> from the right is <code>s[s.size() - 1 - pos]</code>.</figcaption>
</figure>

```cpp
for (std::size_t pos = 0; pos < s.size(); ++pos) {
    char c = s[s.size() - 1 - pos];
}
```

For an empty string the loop body never runs, so the subtraction is safe.

### The complete program

The last digit of many product codes is a **check digit**, chosen so that a weighted sum of all the digits ends in 0. A typing mistake usually breaks the sum. This program checks an EAN-13 barcode, whose weights from the right are 1, 3, 1, 3 and so on.

```cpp
#include <cassert>
#include <iostream>
#include <string>

std::string only_digits(const std::string& text) {
    std::string digits;
    for (char c : text) {
        if (c >= '0' && c <= '9') digits += c;
    }
    return digits;
}

int weighted_sum(const std::string& digits) {
    int sum = 0;
    for (std::size_t pos = 0; pos < digits.size(); ++pos) {
        int value = digits[digits.size() - 1 - pos] - '0';
        sum += (pos % 2 == 0) ? value : 3 * value;
    }
    return sum;
}

int main() {
    assert(only_digits("+1 (555) 010-9999") == "15550109999");
    assert(only_digits("none") == "");

    std::string code = only_digits("4 006381 333931");
    assert(code.size() == 13);
    assert(weighted_sum(code) % 10 == 0);              // valid
    assert(weighted_sum("4006381333932") % 10 != 0);   // last digit mistyped
    std::cout << code << " sum " << weighted_sum(code) << '\n';
}
```

This program prints `4006381333931 sum 90`.

### Practice

1. Write `bool all_digits(const std::string& text)`, which returns `false` for an empty string or if any character isn't a digit. Check it with `"0420"`, `"04a0"`, `"-5"` and `""`.
2. In `weighted_sum`, remove `- '0'`. The sum becomes 1290 instead of 90, because the codes 48 to 57 are added instead of the values 0 to 9. Yet every check still passes: the extra 1200 also ends in 0. Add `assert(weighted_sum(code) == 90);` to catch the mistake, then undo it. A check is useful only if a wrong program can fail it.

**Further reading:** [`std::string`](https://en.cppreference.com/w/cpp/string/basic_string), [`std::isdigit`](https://en.cppreference.com/w/cpp/string/byte/isdigit), which explains the conversion to `unsigned char`

## Check a card number with Luhn
id: luhn_valid
difficulty: easy
minutes: 12
concepts: loops, char arithmetic, std::string, reverse iteration

Payment forms reject mistyped card numbers before calling the bank, using the Luhn checksum. Return `true` if `s` is valid:

- `s` contains digits and spaces only. Spaces are ignored. Any other character makes it invalid.
- There are at least 2 digits.
- Walking the digits from the **right**, double every second digit (the 2nd, 4th, ... from the right); if a doubled value is above 9, subtract 9. The sum of all digits must be divisible by 10.

`"4539 3195 0343 6467"` is valid. `"8273 1232 7352 0569"` is not. `"0"` is not (too short). `"059"` is valid.

### Hints
- Loop from the end: `for (std::size_t i = s.size(); i-- > 0;)` visits `s[s.size() - 1]` down to `s[0]` without unsigned underflow.
- `c - '0'` turns the character `'7'` into the number 7.
- Count digits, not characters, to decide which ones to double: spaces don't move the position.

### Starter
```cpp
#include <string>

bool solve(const std::string& s) {
    return false;
}
```

### Solution
```cpp
#include <string>

bool solve(const std::string& s) {
    int sum = 0, digits = 0;
    for (std::size_t i = s.size(); i-- > 0;) {
        char c = s[i];
        if (c == ' ') continue;
        if (c < '0' || c > '9') return false;
        int d = c - '0';
        if (digits % 2 == 1) {
            d *= 2;
            if (d > 9) d -= 9;
        }
        sum += d;
        ++digits;
    }
    return digits >= 2 && sum % 10 == 0;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(s):
    if any(c not in "0123456789 " for c in s):
        return False
    ds = [int(c) for c in reversed(s) if c != " "]
    if len(ds) < 2:
        return False
    total = 0
    for i, d in enumerate(ds):
        if i % 2:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def extra():
    rng = random.Random(7)
    out = []
    for _ in range(30):
        n = "".join(rng.choice("0123456789") for _ in range(rng.randrange(2, 20)))
        out.append({"s": n})
    return out

CASES = [
        ["4539 3195 0343 6467"],
        ["8273 1232 7352 0569"],
        ["0"],
        ["059"],
        ["00"],
        [" 0 0 "],
        [""],
        ["   "],
        ["4539-3195-0343-6467"],
        ["79927398713"],
        ["79927398710"],
        ["1234567812345670"],
        ["1234567812345678"],
        ["4111111111111111"],
        ["18"],
        ["91"],
        ["4539 3195 0343 646a"],
]


def cases():
    return [dict(zip(['s'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='luhn_valid', title='Check a card number with Luhn', difficulty='easy',
                   summary='loops, char arithmetic, std::string, reverse iteration', params=['s'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto s = gym::as<std::string>(args[0]);
        return gym::timed([&] { return solve(s); });
    });
}
```

### Editorial
Walking from the right makes "every second digit" a simple parity test on a digit counter. Counting characters instead of digits breaks on spaced input, and walking from the left gets the parity wrong for odd-length numbers. The reverse loop `for (std::size_t i = s.size(); i-- > 0;)` is the idiomatic way to count down with an unsigned index: `for (std::size_t i = s.size() - 1; i >= 0; --i)` never ends, because an unsigned value is always `>= 0`, and starts at a huge index when `s` is empty.

## Chapter 1 review
id: cpp_first_review
minutes: 5
summary: The chapter on one page, and a routine for problems that don't name the technique.
concepts: review, choosing a type, choosing a loop, edge cases, testing

**Goal:** choose the right tool from this chapter yourself. The next lab doesn't tell you which one to use.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Count or add up | `int`, or `long long` if it can pass 2 billion | Is an operand converted *before* the calculation? |
| Split into equal groups | `/` and `%` | What if nothing is left over? What if the total is 0? |
| Keep a fraction | `static_cast<double>(a) / b` | Can `b` be 0? |
| Test ranges | `if` and `else if` | The values on both sides of each limit |
| Match fixed values | `switch` | Does every `case` end with `return` or `break`? |
| Look at every value | `for (int x : v)` | Does it work for an empty list? |
| Know the position too | `for (std::size_t i = 0; i < v.size(); ++i)` | `<`, not `<=` |
| Remember something between rounds | A variable declared before the loop | When must it be reset? |
| Read a digit | `c - '0'` | Is `c` known to be a digit? |
| Return two values | `std::pair`, built with `{a, b}` | Are they in the order the task asks for? |

### A routine for a new problem

1. **Restate it.** Write down what goes in, what comes out, and what happens when there is nothing to report.
2. **Work one example by hand.** Notice what you had to remember while reading from left to right. Each of those is a variable.
3. **List the edge cases:** an empty input, a single value, the first and last positions, ties, and the values next to each limit.
4. **Write the simplest version** and check it with `assert` on your example and your edge cases.
5. **Compile with the sanitizer flags** and fix every warning before you submit.

If you get stuck on step 2, return to the lesson that matches your example. You don't need anything from later chapters.

## Find the longest outage
id: longest_outage
difficulty: easy
minutes: 15
summary: Report when the longest outage of a service started and how long it lasted.
concepts: mixed practice

A monitor sends a request to a service once a minute and records the HTTP status code of each response. It records `0` when no response arrives. A check **failed** if it recorded `0` or a code from 500 to 599. Every other code means the service was running.

An outage is an unbroken run of failed checks. Return the longest one as `{start, length}`, where `start` is the index of its first check.

- If several outages are equally long, return the earliest.
- If no check failed, return `{-1, 0}`.

`[200, 500, 0, 200, 503]` gives `{1, 2}`: checks 1 and 2 failed in a row. `[503, 200, 502]` gives `{0, 1}`. `[200, 404]` gives `{-1, 0}`.

There can be 200,000 checks, and an outage can cover all of them.

### Hints
- Work through `[200, 500, 0, 200, 503]` by hand. What do you need to remember when you move from one check to the next?
- You need the length of the outage you are in now, and the best outage so far. One of them goes back to 0 when a check succeeds.
- If the outage you are in has length `run` and ends at index `i`, it started at `i - run + 1`. Compare after every check, so an outage that lasts until the end isn't missed.

### Starter
```cpp
#include <utility>
#include <vector>

std::pair<int, int> solve(const std::vector<int>& checks) {
    return {0, 0};
}
```

### Solution
```cpp
#include <utility>
#include <vector>

std::pair<int, int> solve(const std::vector<int>& checks) {
    int best_start = -1, best = 0;
    int run = 0;   // length of the outage that ends at the current check
    for (std::size_t i = 0; i < checks.size(); ++i) {
        bool failed = checks[i] == 0 || checks[i] / 100 == 5;
        run = failed ? run + 1 : 0;
        if (run > best) {
            best = run;
            best_start = static_cast<int>(i) - run + 1;
        }
    }
    return {best_start, best};
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(checks):
    best_start, best, run = -1, 0, 0
    for i, code in enumerate(checks):
        run = run + 1 if code == 0 or 500 <= code <= 599 else 0
        if run > best:
            best_start, best = i - run + 1, run
    return [best_start, best]


CASES = [
    [200, 500, 0, 200, 503],
    [503, 200, 502],
    [200, 404],
    [],
    [200],
    [0],
    [500, 599, 0],
    [499, 500, 499],
    [200, 599, 599, 404],
    [200, 503, 200, 503, 503, 503],
    [503, 503, 200, 0, 0, 200, 502, 502],
    [0, 0, 0, 200, 500, 500],
    [100, 301, 429, 408, 404],
]


def cases():
    rng = random.Random(11)
    out = [{"checks": c} for c in CASES]
    for _ in range(30):
        n = rng.randrange(1, 40)
        out.append({"checks": [rng.choice([200, 204, 302, 404, 0, 500, 502, 503]) for _ in range(n)]})
    out.append({"checks": [503] * 200_000})
    return out


def build():
    return Problem(slug='longest_outage', title='Find the longest outage', difficulty='easy',
                   summary='mixed practice', params=['checks'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto checks = gym::as<std::vector<int>>(args[0]);
        return gym::timed([&] { return solve(checks); });
    });
}
```

### Editorial
Read the checks once and keep three numbers: the length of the current outage, the longest length so far and where that one started. A failed check makes the current outage one longer. Any other check resets it to 0.

Updating the best result after every check, and not only when an outage ends, handles an outage that lasts until the final check without extra code after the loop. Comparing with `>` keeps the earliest of several equally long outages; `>=` would return the last. Starting `best_start` at -1 and `best` at 0 gives the right answer when nothing failed or the list is empty.

Integer division from the paging lab makes the range test short: `code / 100 == 5` is true for exactly 500 to 599. The test for `0` has to be separate, because `0 / 100` is 0, as it is for every number below 100.

Starting a new scan at every index also gives the right answers, but an outage that covers all 200,000 checks then takes about 20 billion steps. One pass takes 200,000.

# 2 · Functions and references
Write functions, share data through references and reject bad input.

## Write functions
id: cpp_functions
minutes: 8
summary: Split work into functions, declare them before use, and use default arguments and overloads.
concepts: functions, declarations, definitions, default arguments, overloading, void

**Goal:** split a program into functions that are easy to call, check and change. You need the functions, strings and vectors from chapter 1.

A shop calculates a price with tax on the product page, in the cart and on the invoice. The rule changes, someone updates two of the three places, and customers see two prices. Put the rule in one function and every caller gets the same answer. You can also check it with a few `assert` lines, without starting the shop.

### The parts of a function

```cpp
int total_cents(int price_cents, int quantity) {
    return price_cents * quantity;
}
```

| Part | Here | Rule |
|---|---|---|
| Return type | `int` | Write `void` if the function returns nothing |
| Name | `total_cents` | Say what it returns or does |
| Parameters | `int price_cents, int quantity` | Each one has its own type |
| Body | `return ...;` | Every path must return a value, unless the type is `void`. `-Wall` warns about a missing `return`. |

The values you pass in a call are its **arguments**. In `total_cents(250, 3)`, `price_cents` starts as 250 and `quantity` as 3. Two `int` parameters are easy to swap without an error, so choose names that show the order.

### Declare before use

The compiler reads a file from top to bottom. A call works only if the function's name and types are already known. You can put the whole function first, or announce it with a **declaration**, which ends in `;` and has no body:

```cpp
int total_cents(int price_cents, int quantity);   // declaration: enough to call it
```

The function with its body is the **definition**. A program needs exactly one definition of each function, anywhere in its files. Chapter 3 uses this to split a program into several files.

### Default arguments and overloads

| Feature | Write it | Use it when | Common mistake |
|---|---|---|---|
| Default argument | `std::string label(std::string host, int port = 5432);` | Most callers want the same value | Giving a default to a parameter and none to the ones after it |
| Overloads: several functions with one name | `double average(int a, int b);` and `double average(std::vector<int> v);` | They do the same thing for different types | Using one name for different jobs |

The compiler picks an overload from the types of the arguments. The return type plays no part in the choice. If two overloads fit equally well, the call doesn't compile.

### The complete program

`std::to_string` from `<string>` turns a number into text, and `+` joins strings.

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

int total_cents(int price_cents, int quantity);   // defined after main

std::string label(std::string host, int port = 5432) {
    return host + ":" + std::to_string(port);
}

double average(int a, int b) {
    return (a + b) / 2.0;
}

double average(std::vector<int> v) {
    if (v.empty()) return 0.0;
    long long sum = 0;
    for (int x : v) sum += x;
    return static_cast<double>(sum) / static_cast<double>(v.size());
}

int main() {
    assert(total_cents(250, 3) == 750);

    assert(label("db") == "db:5432");             // uses the default port
    assert(label("cache", 6379) == "cache:6379");

    assert(average(3, 4) == 3.5);
    std::vector<int> scores{1, 2, 3, 4};
    assert(average(scores) == 2.5);

    std::cout << label("db") << ' ' << total_cents(199, 2) << '\n';
}

int total_cents(int price_cents, int quantity) {
    return price_cents * quantity;
}
```

This program prints `db:5432 398`.

Each call to `average(scores)` copies the whole vector into `v`. That is harmless for four values and slow for four million. The next lesson fixes it.

### Practice

1. Delete the declaration of `total_cents` above `main`. The compiler reports that `total_cents` isn't declared where `main` calls it. Undo it.
2. Write `bool is_even(int n)` and `int count_even(std::vector<int> v)`, which calls it. Check them with an empty vector, `{1, 3}` and `{2, 3, -4}`.

**Further reading:** [Default arguments](https://en.cppreference.com/w/cpp/language/default_arguments), [A function should perform a single logical operation](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rf-logical)

## Copies and references
id: cpp_basics
minutes: 10
summary: Pass large values without copying them, change the caller's variable on purpose, and return results.
concepts: references, const&, pass by value, return values, structured bindings

**Goal:** decide whether a function gets a copy or works on the caller's variable. You need functions from the previous lesson.

You write a function that caps every value in a list at 100. It runs without an error, and the list is unchanged. In Python or JavaScript, a function that changes a list changes the caller's list. In C++ a plain parameter is a **copy**: the function changed its own list, which disappeared when it returned.

<figure class="diagram">
<svg role="img" aria-label="A plain parameter x is a second box holding a copy of hits; a reference parameter x is a second name for the same box" viewBox="0 0 480 140" width="480" style="max-width:100%" text-anchor="middle">
<text x="115" y="18" class="d-text d-bold">int x: a copy</text>
<rect x="20" y="42" width="80" height="40" rx="4" class="d-a"/><text x="60" y="67" class="d-text">1</text><text x="60" y="102" class="d-muted">hits</text>
<rect x="130" y="42" width="80" height="40" rx="4" class="d-c"/><text x="170" y="67" class="d-text">1</text><text x="170" y="102" class="d-muted">x</text>
<text x="115" y="128" class="d-muted">++x leaves hits at 1</text>
<text x="355" y="18" class="d-text d-bold">int&amp; x: a reference</text>
<rect x="315" y="42" width="80" height="40" rx="4" class="d-a"/><text x="355" y="67" class="d-text">1</text><text x="355" y="102" class="d-muted">hits and x</text>
<text x="355" y="128" class="d-muted">++x makes hits 2</text>
</svg>
<figcaption>A copy is a second variable. A reference is a second name for the same variable.</figcaption>
</figure>

### A second name for a variable

Put `&` after the type to make a **reference**:

```cpp
int a = 10;
int& r = a;   // r is another name for a
r = 20;       // a is now 20
```

A reference must be given its variable when it is created, and it stays with that variable. `r = b;` later copies the value of `b` into `a`. It doesn't make `r` refer to `b`.

The same `&` works for parameters and in a range-for:

| Write | `x` is | Use it when |
|---|---|---|
| `for (int x : v)` | A copy of each element | You only read small values |
| `for (int& x : v)` | The element itself | You want to change the elements |
| `for (const std::string& x : v)` | The element, which you can't change | You read values that are expensive to copy |

### Choose the parameter type

| The function needs to | Write | Example |
|---|---|---|
| Read a small value, such as `int`, `double`, `bool` or `char` | `T` | `int port` |
| Read a string, a vector or another large value | `const T&` | `const std::string& host` |
| Change the caller's variable | `T&` | `std::vector<int>& readings` |

`const T&` avoids the copy, and the compiler rejects any attempt to change the value. A reader who sees `T&` knows that the function may change what they pass.

### Return results

Return results by value, including strings and vectors. The compiler builds the result directly in the caller or moves it there cheaply, so you don't need a reference parameter to save a copy.

For two results, return a `std::pair`. **Structured bindings** give its parts names in one step:

```cpp
auto [lo, hi] = min_max(v);
```

Never return a reference to a variable created inside the function. That variable no longer exists after the return, so using the reference is undefined behavior. The compiler warns: `reference to local variable`.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <utility>
#include <vector>

void bump(int& x) {
    ++x;
}

// Raises every value below the limit to the limit.
void raise_to(std::vector<int>& v, int limit) {
    for (int& x : v) {
        if (x < limit) x = limit;
    }
}

// Smallest and largest value. v must not be empty.
std::pair<int, int> min_max(const std::vector<int>& v) {
    int lo = v[0], hi = v[0];
    for (int x : v) {
        if (x < lo) lo = x;
        if (x > hi) hi = x;
    }
    return {lo, hi};
}

int main() {
    int hits = 1;
    bump(hits);
    assert(hits == 2);

    std::vector<int> levels{4, -2, 9};
    raise_to(levels, 0);
    assert(levels[1] == 0);

    auto [lo, hi] = min_max(levels);
    assert(lo == 0);
    assert(hi == 9);
    std::cout << lo << " to " << hi << '\n';
}
```

This program prints `0 to 9`. The comment above `min_max` states what the caller must guarantee, because `v[0]` doesn't exist in an empty vector.

### Practice

1. In `raise_to`, change `int& x` to `int x`. The program compiles, and the check on `levels[1]` fails, because only the copy changed. Undo it.
2. Change the parameter of `min_max` to `std::vector<int>&` and call `min_max({4, -2, 9})`. The compiler refuses: a plain reference needs a variable that it may change. With `const` the call works. Undo it.
3. Write `void swap_values(int& a, int& b)`, which exchanges two variables. Check it with two different values and with two equal ones.

**Further reading:** [References](https://en.cppreference.com/w/cpp/language/reference), [How to pass information to functions](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rf-conventional)

## Clamp sensor readings in place
id: clamp_all
difficulty: easy
minutes: 8
concepts: references, std::vector, range-for, return values

A sensor sends readings with spikes. Write `int solve(std::vector<int>& readings, int lo, int hi)` that changes `readings` **in place** so every value lies in `[lo, hi]` (values below `lo` become `lo`, above `hi` become `hi`), and returns how many values it changed. `lo ≤ hi`.

`{5, -3, 120, 40}` with `lo = 0`, `hi = 100` becomes `{5, 0, 100, 40}` and returns 2.

### Hints
- `for (int& x : readings)` gives a reference to each element; `for (int x : readings)` gives a copy, and writing to it changes nothing.

### Starter
```cpp
#include <vector>

int solve(std::vector<int>& readings, int lo, int hi) {
    return 0;
}
```

### Solution
```cpp
#include <vector>

int solve(std::vector<int>& readings, int lo, int hi) {
    int changed = 0;
    for (int& x : readings) {
        int y = x < lo ? lo : (x > hi ? hi : x);
        if (y != x) {
            x = y;
            ++changed;
        }
    }
    return changed;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(readings, lo, hi):
    out = [min(max(x, lo), hi) for x in readings]
    return [sum(a != b for a, b in zip(readings, out)), out]


def extra():
    rng = random.Random(3)
    return [{"readings": [rng.randrange(-50, 150) for _ in range(rng.randrange(0, 30))], "lo": 0, "hi": 100}
            for _ in range(5)]

CASES = [
        [[5, -3, 120, 40], 0, 100],
        [[], 0, 1],
        [[7, 7, 7], 7, 7],
        [[1, 2, 3], 5, 9],
        [[-2147483648, 2147483647], -1, 1],
]


def cases():
    return [dict(zip(['readings', 'lo', 'hi'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='clamp_all', title='Clamp sensor readings in place', difficulty='easy',
                   summary='references, std::vector, range-for, return values', params=['readings', 'lo', 'hi'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto readings = gym::as<std::vector<int>>(args[0]);
        auto lo = gym::as<int>(args[1]);
        auto hi = gym::as<int>(args[2]);
        return gym::timed([&] {
            int changed = solve(readings, lo, hi);
            return std::make_pair(changed, readings);
        });
    });
}
```

### Editorial
The grader checks both the return value and the vector after the call, so a solution that loops over copies (`for (int x : readings)`) returns the right count but leaves the readings unchanged. `std::clamp` from `<algorithm>` computes `y` in one call. Counting only real changes means a value already equal to a bound isn't counted.

## Validate input by hand
id: cpp_validation
minutes: 8
summary: Accept only the exact format, and limit the length before you calculate.
concepts: input validation, overflow, std::stoi, early return, sentinel values

**Goal:** turn text into a number only when every character is acceptable. You need digits and strings from chapter 1 and `const T&` from the previous lesson.

A settings file says `volume = 50O`, with the letter O instead of a zero. A forgiving parser reads 50 and starts the program with a setting nobody chose. A strict one rejects the line and says so. Text from users, files and networks should be treated as wrong until you have checked it.

### Say what you accept

Write the rule before the code. For a percentage: *one to three digits, no other characters, no leading zero except `0` itself, and a value of at most 100.* Everything else is rejected, including input you didn't think of.

Check in this order, because each step makes the next one safe:

<figure class="diagram">
<svg role="img" aria-label="Check the length, then each character, then the value; any failure returns -1" viewBox="0 0 480 126" width="480" style="max-width:100%" text-anchor="middle">
<rect x="4" y="10" width="118" height="46" rx="7" class="d-a"/><text x="63" y="30" class="d-text d-bold">1 · Length</text><text x="63" y="47" class="d-muted">1 to 3 characters</text>
<path class="d-line" d="M126 33L174 33" marker-end="url(#d-arrow)"/>
<rect x="181" y="10" width="118" height="46" rx="7" class="d-a"/><text x="240" y="30" class="d-text d-bold">2 · Characters</text><text x="240" y="47" class="d-muted">digits only</text>
<path class="d-line" d="M303 33L351 33" marker-end="url(#d-arrow)"/>
<rect x="358" y="10" width="118" height="46" rx="7" class="d-a"/><text x="417" y="30" class="d-text d-bold">3 · Value</text><text x="417" y="47" class="d-muted">at most 100</text>
<path class="d-line" d="M63 60L63 88" marker-end="url(#d-arrow)"/><path class="d-line" d="M240 60L240 88" marker-end="url(#d-arrow)"/><path class="d-line" d="M417 60L417 88" marker-end="url(#d-arrow)"/>
<rect x="4" y="94" width="472" height="28" rx="7" class="d-c"/><text x="240" y="113" class="d-text">any failure: return -1 at once</text>
</svg>
<figcaption>A failed check returns immediately, so later steps can rely on the earlier ones.</figcaption>
</figure>

### Build the number

Read the digits from left to right. For each one, multiply the value so far by 10 and add the digit. For `"427"` the value goes from 4 to 42 to 427:

```cpp
value = value * 10 + (c - '0');
```

After about ten digits this overflows an `int`, which is undefined behavior. Checking the length first prevents it: three digits can't exceed 999.

### Report a failure

The function returns `-1` for bad input. A value like this, which can't be a real answer, is called a **sentinel**. Mention it in a comment, because a caller who forgets to check it will use -1 as a percentage. Chapter 13 introduces `std::optional`, which makes "no value" part of the type.

### Why not `std::stoi`?

`std::stoi` from `<string>` converts text to an `int`, but it is built to be forgiving:

| Input | `std::stoi` | A strict check |
|---|---|---|
| `"42"` | 42 | 42 |
| `" 42"` | 42: skips spaces in front | Rejected |
| `"+42"` | 42: accepts a sign | Rejected |
| `"42abc"` | 42: stops at the first other character | Rejected |
| `""`, `"abc"`, `"99999999999"` | Throws an exception, which ends the program unless it is handled. Chapter 16 explains how. | Rejected |

Use it for text your own program wrote, not to decide whether input is valid.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <string>

// The value of "0" to "100", or -1 if s is anything else.
int parse_percent(const std::string& s) {
    if (s.empty() || s.size() > 3) return -1;
    if (s.size() > 1 && s[0] == '0') return -1;   // "07" is rejected, "0" is not
    int value = 0;
    for (char c : s) {
        if (c < '0' || c > '9') return -1;
        value = value * 10 + (c - '0');
    }
    if (value > 100) return -1;
    return value;
}

int main() {
    assert(parse_percent("0") == 0);
    assert(parse_percent("42") == 42);
    assert(parse_percent("100") == 100);

    assert(parse_percent("101") == -1);
    assert(parse_percent("07") == -1);
    assert(parse_percent("-5") == -1);
    assert(parse_percent("4 2") == -1);
    assert(parse_percent("") == -1);
    assert(parse_percent("99999999999") == -1);

    assert(std::stoi(" +42abc") == 42);           // too forgiving for a check
    std::cout << parse_percent("50") << ' ' << parse_percent("50O") << '\n';
}
```

This program prints `50 -1`. More checks reject input than accept it, because there are more ways to be wrong.

### Practice

1. Remove `|| s.size() > 3` and run with the sanitizer flags. The check with eleven digits now reports a `signed integer overflow`. Undo it.
2. Write `int parse_hour(const std::string& s)`, which accepts exactly two digits from `"00"` to `"23"` and returns -1 otherwise. A leading zero is required this time. Check `"00"`, `"09"`, `"23"`, `"24"`, `"9"` and `"1a"`.

**Further reading:** [`std::stoi`](https://en.cppreference.com/w/cpp/string/basic_string/stol)

## Validate a port number
id: parse_port
difficulty: easy
minutes: 10
concepts: std::string, char, integers, validation

Config loaders reject bad ports before they reach `bind()`. Return the port in `s` as an `int`, or `-1` if `s` isn't one: only ASCII digits, no sign, no spaces, no leading zero (except `"0"` itself, which is invalid as a port), value 1 to 65535.

`"8080"` gives 8080. `"08080"`, `"65536"`, `" 80"`, `"+80"` and `""` give -1.

### Hints
- Loop over `s` with `for (char c : s)` and check `c >= '0' && c <= '9'`.
- Accumulate in a `long long` and stop as soon as the value passes 65535, so a 40-digit string can't overflow.

### Starter
```cpp
#include <string>

int solve(const std::string& s) {
    return -1;
}
```

### Solution
```cpp
#include <string>

int solve(const std::string& s) {
    if (s.empty() || s.size() > 5 || s[0] == '0') return -1;
    long long value = 0;
    for (char c : s) {
        if (c < '0' || c > '9') return -1;
        value = value * 10 + (c - '0');
    }
    return value <= 65535 ? static_cast<int>(value) : -1;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(s):
    if not s or not all("0" <= c <= "9" for c in s) or s[0] == "0" or len(s) > 5:
        return -1
    v = int(s)
    return v if 1 <= v <= 65535 else -1

CASES = [
        ["8080"],
        ["1"],
        ["65535"],
        ["65536"],
        ["0"],
        ["08080"],
        [" 80"],
        ["+80"],
        [""],
        ["80a"],
        ["99999999999999999999999999"],
        ["443"],
        ["-1"],
        ["\u0663"],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['s'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='parse_port', title='Validate a port number', difficulty='easy',
                   summary='std::string, char, integers, validation', params=['s'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto s = gym::as<std::string>(args[0]);
        return gym::timed([&] { return solve(s); });
    });
}
```

### Editorial
`std::stoi` would accept `" 80"`, `"+80"` and `"80a"` (it skips spaces and stops at garbage) and throws on overflow. A hand-written loop states exactly what is allowed. Checking the length first bounds the value, so the accumulator can't overflow. The last case is a non-ASCII digit: comparing with `'0'` and `'9'` rejects it, whereas `std::isdigit` on a negative `char` is undefined behavior.

## Chapter 2 review
id: cpp_functions_review
minutes: 5
summary: Parameters, results and validation on one page, and how to split a problem into functions.
concepts: review, choosing parameters, splitting a problem, all or nothing

**Goal:** design a function's inputs and outputs yourself. The next lab combines this chapter with chapter 1.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Read a small value | `int x` | |
| Read a string or vector | `const std::string& s` | Does the function promise not to change it? |
| Change the caller's variable | `std::vector<int>& v` | Is that clear from the function's name? |
| Change each element | `for (int& x : v)` | Is the `&` there? |
| Return two results | `std::pair` and `auto [a, b] = ...` | Is the order documented? |
| Report bad input | A sentinel such as -1 | Can it ever be a valid answer? |
| Turn digits into a number | `value = value * 10 + (c - '0')` | Is the length limited first? |

### Split the problem

1. **Find a part you can name,** such as "read one percentage". If you can say what goes in and what comes out, it can be a function.
2. **Check that part alone** with `assert` before you use it.
3. **Write the main function** in terms of the parts. It should read like your description of the task.

### All or nothing

A function that changes the caller's data and then fails halfway leaves the data half changed. The caller can't tell which part to trust. When a task says "leave it unchanged if anything is wrong", do the risky work on your own variables first. Change the caller's data only when nothing can fail any more. Later chapters rely on this habit for files and databases.

## Add levels from a settings line
id: append_levels
difficulty: medium
minutes: 18
summary: Read a line of percentages and add them to a list, or change nothing if any part is wrong.
concepts: mixed practice

A lighting controller keeps a list of brightness levels. A settings line adds more of them, separated by commas, such as `10,0,100`.

Write `int solve(std::vector<int>& levels, const std::string& line)`:

- If every part of `line` is a valid level, add the levels to the end of `levels` in order and return how many you added.
- If any part is invalid, return `-1` and leave `levels` exactly as it was.

A valid level is a whole number from 0 to 100 written with digits only. A sign, a space, an empty part or an extra leading zero makes it invalid. So does an empty line.

| `levels` before | `line` | Returns | `levels` after |
|---|---|---|---|
| `{5}` | `"10,0,100"` | 3 | `{5, 10, 0, 100}` |
| `{5}` | `"10,,3"` | -1 | `{5}` |
| `{}` | `"7,101"` | -1 | `{}` |
| `{}` | `"08"` | -1 | `{}` |

A part can have any number of digits.

### Hints
- Which piece of this task could be a function of its own, with one string going in and one number coming out?
- Collect characters in a string until you reach a comma. Then handle the finished part and start a new one. The last part has no comma after it.
- `"10,,3"` must not leave the 10 behind. Keep the new levels in your own vector until the whole line has passed.

### Starter
```cpp
#include <string>
#include <vector>

int solve(std::vector<int>& levels, const std::string& line) {
    return 0;
}
```

### Solution
```cpp
#include <string>
#include <vector>

// The value of "0" to "100", or -1 if s is anything else.
int parse_level(const std::string& s) {
    if (s.empty() || s.size() > 3) return -1;
    if (s.size() > 1 && s[0] == '0') return -1;
    int value = 0;
    for (char c : s) {
        if (c < '0' || c > '9') return -1;
        value = value * 10 + (c - '0');
    }
    return value <= 100 ? value : -1;
}

int solve(std::vector<int>& levels, const std::string& line) {
    std::vector<int> added;
    std::string part;
    for (std::size_t i = 0; i <= line.size(); ++i) {
        if (i < line.size() && line[i] != ',') {
            part += line[i];
            continue;
        }
        int level = parse_level(part);   // a comma or the end of the line
        if (level == -1) return -1;
        added.push_back(level);
        part = "";
    }
    for (int level : added) levels.push_back(level);
    return static_cast<int>(added.size());
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def level(part):
    if not part or len(part) > 3 or any(c not in "0123456789" for c in part):
        return None
    if len(part) > 1 and part[0] == "0":
        return None
    return int(part) if int(part) <= 100 else None


def reference(levels, line):
    added = [level(part) for part in line.split(",")]
    if None in added:
        return [-1, levels]
    return [len(added), levels + added]


CASES = [
    [[5], "10,0,100"],
    [[5], "10,,3"],
    [[], "7,101"],
    [[], "08"],
    [[], ""],
    [[1, 2], "0"],
    [[], "100"],
    [[3], "7,"],
    [[3], ",7"],
    [[3], ","],
    [[3], "1,2,00"],
    [[3], "1,2,-4"],
    [[3], "1,+2"],
    [[3], "1, 2"],
    [[3], "1,2x"],
    [[3], "50,99999999999999999999"],
    [[3], "4294967297"],
    [[101, -7], "9,9,9"],
]


def cases():
    rng = random.Random(5)
    out = [{"levels": levels, "line": line} for levels, line in CASES]
    for _ in range(30):
        parts = [str(rng.randrange(0, 101)) for _ in range(rng.randrange(1, 12))]
        if rng.random() < 0.4:
            parts[rng.randrange(len(parts))] = rng.choice(["", "101", "05", "7a", "-1", "999", " 3"])
        out.append({"levels": [rng.randrange(0, 101) for _ in range(rng.randrange(0, 5))], "line": ",".join(parts)})
    return out


def build():
    return Problem(slug='append_levels', title='Add levels from a settings line', difficulty='medium',
                   summary='mixed practice', params=['levels', 'line'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto levels = gym::as<std::vector<int>>(args[0]);
        auto line = gym::as<std::string>(args[1]);
        return gym::timed([&] {
            int added = solve(levels, line);
            return std::make_pair(added, levels);
        });
    });
}
```

### Editorial
The task splits into two jobs. `parse_level` decides whether one part is a valid level, exactly like the percentage in the lesson. `solve` finds the parts and decides what to do with them. You can check each one without the other.

The loop runs one step past the last character, so the end of the line finishes a part just as a comma does. Without that extra step, the last level is lost. It also handles the empty cases without special code: `""`, `"7,"` and `","` all contain an empty part, which `parse_level` rejects.

The new levels go into `added` first. Adding them directly to `levels` works for every valid line, but `"10,,3"` would leave the 10 behind. Writing to the caller's vector only after the last check gives the all-or-nothing result.

Limiting a part to three characters rejects `99999999999999999999` before the calculation, so the value can't overflow.

# 3 · Build, test and debug
Split a program into files, build and test it with CMake, write tests that find bugs and use a debugger.

## Headers, namespaces and the build
id: cpp_headers
minutes: 9
summary: Split a program into header and source files, use namespaces, and compile and link it.
concepts: header files, #pragma once, namespaces, translation units, linker

**Goal:** split a program into files that compile separately. You need function declarations and definitions from chapter 2.

Your program and its test both need the function `mean`. If you copy it into both files, someone will fix one copy and forget the other. If the whole program is one file, every small change recompiles all of it, and the test can't use `mean` without bringing along `main`. Real programs therefore put shared functions in files of their own.

### Three files

A **header** announces the functions, so that other files can call them. `stats.hpp`:

```cpp
#pragma once
#include <vector>

namespace stats {

// Mean of xs, or 0 if xs is empty.
double mean(const std::vector<double>& xs);

}  // namespace stats
```

A **source file** defines them. `stats.cpp`:

```cpp
#include "stats.hpp"

namespace stats {

namespace {   // only this file can use what is in here

double sum(const std::vector<double>& xs) {
    double total = 0;
    for (double x : xs) total += x;
    return total;
}

}  // namespace

double mean(const std::vector<double>& xs) {
    if (xs.empty()) return 0.0;
    return sum(xs) / static_cast<double>(xs.size());
}

}  // namespace stats
```

Any other file includes the header and calls the function. `main.cpp`:

```cpp
#include <iostream>
#include "stats.hpp"

int main() {
    std::cout << stats::mean({1.0, 2.0, 6.0}) << '\n';
}
```

| Write | Meaning | Common mistake |
|---|---|---|
| `#include <vector>` | Paste in a header of the standard library or another installed library | Relying on another header to include it for you |
| `#include "stats.hpp"` | Paste in your own header. The search starts in the folder of the including file. | Including a `.cpp` file, which defines its functions twice |
| `#pragma once` | Paste this header at most once into each source file | Leaving it out, so that types in the header are defined twice |
| `namespace stats { ... }` | Put `stats::` in front of these names, so that they can't clash with another library's | Writing `using namespace std;` in a header, which affects every file that includes it |
| `namespace { ... }` | Keep these names inside this source file | Using it in a header |

### Compile, then link

```sh
g++ -std=c++20 -Wall -Wextra -c stats.cpp   # makes stats.o
g++ -std=c++20 -Wall -Wextra -c main.cpp    # makes main.o
g++ stats.o main.o -o app                   # links them into app
./app
```

The program writes `3`.

<figure class="diagram">
<svg role="img" aria-label="stats.cpp and main.cpp each include stats.hpp and are compiled separately into stats.o and main.o; the linker joins both into app" viewBox="0 0 480 150" width="480" style="max-width:100%" text-anchor="middle">
<rect x="4" y="12" width="122" height="46" rx="7" class="d-a"/><text x="65" y="32" class="d-text d-bold">stats.cpp</text><text x="65" y="49" class="d-muted">+ stats.hpp</text>
<rect x="4" y="80" width="122" height="46" rx="7" class="d-a"/><text x="65" y="100" class="d-text d-bold">main.cpp</text><text x="65" y="117" class="d-muted">+ stats.hpp</text>
<path class="d-line" d="M130 35L192 35" marker-end="url(#d-arrow)"/><text x="160" y="27" class="d-text">g++ -c</text>
<path class="d-line" d="M130 103L192 103" marker-end="url(#d-arrow)"/><text x="160" y="95" class="d-text">g++ -c</text>
<rect x="200" y="12" width="96" height="46" rx="7" class="d-b"/><text x="248" y="32" class="d-text d-bold">stats.o</text><text x="248" y="49" class="d-muted">has mean</text>
<rect x="200" y="80" width="96" height="46" rx="7" class="d-b"/><text x="248" y="100" class="d-text d-bold">main.o</text><text x="248" y="117" class="d-muted">needs mean</text>
<path class="d-line" d="M300 35L370 60" marker-end="url(#d-arrow)"/><path class="d-line" d="M300 103L370 78" marker-end="url(#d-arrow)"/><text x="332" y="74" class="d-text">link</text>
<rect x="378" y="46" width="98" height="46" rx="7" class="d-c"/><text x="427" y="66" class="d-text d-bold">app</text><text x="427" y="83" class="d-muted">executable</text>
</svg>
<figcaption>Each source file is compiled on its own. The linker connects calls to definitions.</figcaption>
</figure>

A source file together with everything it includes is a **translation unit**. While compiling `main.cpp`, the compiler sees only the declaration of `mean`, and that is enough to check the call. The **linker** then finds the definition in `stats.o`. After a change to `stats.cpp`, you rebuild `stats.o` and link again; `main.o` stays as it is.

### What goes where

| You have | Put it in | Why |
|---|---|---|
| A function that other files call | Declaration in the header, definition in one `.cpp` | A program may define it only once |
| A helper for one file | An unnamed namespace in that `.cpp` | Other files can't call it or clash with it |
| A shared constant | The header, as `inline constexpr double kLimit = 0.5;` | Every file sees the value |
| A very short function | The header, marked `inline` | `inline` allows the same definition in several files |

### When linking fails

Linker messages have no line number, only the name of a function.

| Message | Cause | Fix |
|---|---|---|
| `undefined reference to 'stats::mean(...)'` | Declared and called, but no definition was linked | Add the missing `.o` file, or check that the definition has the same namespace and parameter types |
| `multiple definition of 'stats::mean(...)'` | Defined in two object files, usually because the header holds the definition | Move the definition to a `.cpp`, or mark it `inline` |

On macOS the first message reads `Undefined symbols` and the second `duplicate symbol`.

### Practice

Save the three files in one folder and build them.

1. Link without `stats.o`: `g++ main.o -o app`. The linker reports an undefined reference to `stats::mean`, although `main.cpp` compiled without a warning.
2. In `main.cpp`, call `stats::sum` instead of `stats::mean`. This time the compiler refuses, because the header doesn't mention `sum`. Undo it.
3. Add `double largest(const std::vector<double>& xs)` to the header and the source file, and decide what it returns for an empty vector. Write that decision in the header, where callers will read it.

**Further reading:** [Phases of translation](https://en.cppreference.com/w/cpp/language/translation_phases), [Source files](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-source)

## Read errors and warnings
id: cpp_messages
minutes: 7
summary: Find the line that matters in compiler errors, warnings and sanitizer reports.
concepts: compiler errors, warnings, sanitizers, undefined behavior

**Goal:** get from a long report to the line you need to change. You need the compiler flags from chapter 1.

One missing character can fill the screen with messages. Most of it is detail for the authors of the library. A few habits find the useful line quickly.

### Compiler errors

Here is the start of a function with a mistake in line 5:

```text
4  int count_failed(const std::vector<int>& codes) {
5      int failed = 0
6      for (int c : codes) {
```

GCC reports:

```text
count.cpp:6:5: error: expected ',' or ';' before 'for'
```

This means file `count.cpp`, line 6, column 5. The compiler noticed the problem at `for`, but the `;` is missing at the end of line 5. When the marked line looks right, check the line before it.

| Habit | Reason |
|---|---|
| Fix the first error, then compile again | Later errors often follow from the first |
| Look for `error:` and skip `note:` at first | Notes list what else the compiler tried |
| If the error is inside a library file, find the line that names your file, such as `count.cpp:12:14: required from here` | The library is fine; your call gave it a type it can't use |
| Read the types in the message | `no match for 'operator<' (operand types are 'Host' and 'Host')` says that sorting needs `<`, which `Host` doesn't have |

### Warnings

A program with warnings still builds, but each warning may be a bug. Turn on `-Wall -Wextra` from the first day, and keep the count at zero so that a new warning stands out. Teams often add `-Werror` to their automatic builds, which turns warnings into errors.

| Warning | Usually means |
|---|---|
| `-Wunused-variable` | You computed something and then used another name |
| `-Wsign-compare` | An `int` is compared with a `size()`, so a negative number becomes huge |
| `-Wparentheses` | `if (x = 5)` instead of `if (x == 5)` |
| `-Wreturn-type` | Some path through the function returns nothing |

### Sanitizer reports

Some mistakes can only be seen while the program runs. This loop goes one step too far:

```cpp
std::vector<int> codes{200, 503};
int failed = 0;
for (std::size_t i = 0; i <= codes.size(); ++i) {   // line 7
    if (codes[i] >= 500) ++failed;                  // line 8
}
```

Built without sanitizers, it may even write the right answer. This is **undefined behavior**: the language makes no promise about what happens. Built with `-g -fsanitize=address,undefined`, it stops with a long report. Three lines matter:

```text
ERROR: AddressSanitizer: heap-buffer-overflow on address 0x502000000018 ...
READ of size 4 at 0x502000000018 thread T0
    #0 0x5605eb7976f2 in main count.cpp:8
```

They say what went wrong, whether it was a read or a write, and where. Below `#0`, each line is the caller of the one above. Take the first line that names your own file.

| Flag | Finds |
|---|---|
| `-fsanitize=address` | Access outside a list or string, use of memory after it was freed, and leaks on Linux |
| `-fsanitize=undefined` | Signed overflow, division by zero for integers, invalid shifts |
| `-fsanitize=thread` | Two threads that use the same variable without coordination. It needs a build of its own. |

A sanitizer checks only the code that runs. If no test reaches the bad line, there is no report. The next lessons build such tests.

### Practice

1. Write the loop above as a complete program and save it as `count.cpp`. Build it with sanitizers and find the line number in the report. Then replace `<=` with `<`; the report disappears.
2. Remove a `;` from any program of yours. Compare the reported line with the line you changed.
3. Add `int big = 2147483647; ++big;` and write `big` to the screen. The undefined-behavior sanitizer reports a `signed integer overflow` and lets the program continue.

**Further reading:** [GCC warning options](https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html), [AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html), [UndefinedBehaviorSanitizer](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html)

## Build and test with CMake
id: cpp_cmake
minutes: 9
summary: A two-target CMake project, debug and sanitizer builds side by side, and tests run by ctest.
concepts: CMake, targets, build directory, build types, ctest, compile_commands.json

**Goal:** build and test a project of any size with the same three commands. You need the three files from *Headers, namespaces and the build*.

With three files you can type the compiler commands yourself. With thirty, you forget to rebuild one, or a colleague uses other flags and gets another result. **CMake** is the most widely used tool for this in C++. You describe the project once, and it works out what to compile on Linux, macOS and Windows.

**Local experiment** · Put `stats.hpp`, `stats.cpp` and `main.cpp` in a folder and add the two files below. You need CMake 3.20 or newer.

### The test and the project file

A test is a program that returns a number other than 0 when something is wrong. `stats_test.cpp`:

```cpp
#include <iostream>
#include "stats.hpp"

int main() {
    if (stats::mean({}) != 0.0 || stats::mean({2.0, 4.0}) != 3.0) {
        std::cerr << "mean is wrong\n";
        return 1;
    }
}
```

`CMakeLists.txt`:

```cmake
cmake_minimum_required(VERSION 3.20)
project(stats CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)          # lets editors find your headers

option(SANITIZE "Build with AddressSanitizer and UBSan" OFF)
add_compile_options(-Wall -Wextra)
if(SANITIZE)
  add_compile_options(-fsanitize=address,undefined)
  add_link_options(-fsanitize=address,undefined)
endif()

add_library(stats stats.cpp)                   # the code under test, compiled once
target_include_directories(stats PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_executable(app main.cpp)
target_link_libraries(app PRIVATE stats)

enable_testing()
add_executable(stats_test stats_test.cpp)
target_link_libraries(stats_test PRIVATE stats)
add_test(NAME stats_test COMMAND stats_test)
```

The libraries and programs in this file are its **targets**. The code is in a library, so the program and the test use the same compiled functions, and the test needs no copy of `main`.

| Command | Says |
|---|---|
| `add_library(stats stats.cpp)` | Compile these files into a library named `stats` |
| `add_executable(app main.cpp)` | Build a program named `app` |
| `target_include_directories(stats PUBLIC ...)` | Headers are in this folder, for `stats` and for every target that links to it |
| `target_link_libraries(app PRIVATE stats)` | `app` uses `stats` and gets its `PUBLIC` settings |
| `add_test(NAME ... COMMAND ...)` | `ctest` runs this program and expects it to return 0 |

### Configure, build, test

```sh
cmake -B build/debug -DCMAKE_BUILD_TYPE=Debug -DSANITIZE=ON
cmake --build build/debug
ctest --test-dir build/debug --output-on-failure
```

| Step | Does | Repeat it when |
|---|---|---|
| Configure: `cmake -B` | Reads `CMakeLists.txt` and writes build files into the folder after `-B` | You want other options. The build step notices changes to `CMakeLists.txt` by itself. |
| Build: `cmake --build` | Compiles what changed and links | You changed the code |
| Test: `ctest` | Runs every test and reports the failures | After each build |

`ctest` ends with `100% tests passed`. Everything CMake creates is in `build`, so you can delete that folder at any time. Keep it out of version control.

### Two builds side by side

Use one build for development and another for the program you ship:

```sh
cmake -B build/release -DCMAKE_BUILD_TYPE=Release
cmake --build build/release
./build/release/app
```

| Build type | Flags with GCC and Clang | Use it for |
|---|---|---|
| `Debug` | `-g` | Development, sanitizers and the debugger |
| `Release` | `-O3 -DNDEBUG` | Measuring and shipping |
| None given | Neither | Nothing: it is slow and hard to debug |

`-DNDEBUG` removes every `assert`. If you write `assert(save(data))`, a release build never saves. Call the function first and check its result afterwards.

### Practice

1. In `stats.cpp`, delete the line that handles an empty vector, then build and test again. `ctest` shows `mean is wrong`: 0 divided by 0 gives a value that isn't equal to anything, including 0. Undo it.
2. Change only `main.cpp` and build. The output shows that `main.cpp` is compiled and `stats.cpp` isn't.
3. Remove `target_link_libraries(stats_test PRIVATE stats)` and build. Everything compiles, because `stats.hpp` is in the same folder, but the linker reports an undefined reference to `stats::mean`. Undo it.

**Further reading:** [CMake tutorial](https://cmake.org/cmake/help/latest/guide/tutorial/index.html), [ctest](https://cmake.org/cmake/help/latest/manual/ctest.1.html)

## Test your code
id: cpp_testing
minutes: 9
summary: Turn a description into test cases, report every failure, and check that a test can fail.
concepts: testing, edge cases, table of cases, CHECK macro, function pointers

**Goal:** choose a few inputs that catch the likely mistakes. You need functions and vectors, and a `struct`, which this lesson introduces.

You write `is_leap(year)`, try 2024 and 2023, and both answers are right. In the year 2100 your calendar is one day off. Checking more ordinary years wouldn't have helped. A good test asks which mistakes are likely and picks an input for each.

### From the description to the cases

A year is a leap year if it is divisible by 4. Years divisible by 100 are not, unless they are divisible by 400.

| Part of the description | Code that ignores it | Input that shows it |
|---|---|---|
| Divisible by 4 | `return year % 2 == 0;` | 2022 must be false |
| Not if divisible by 100 | `return year % 4 == 0;` | 1900 must be false |
| Unless divisible by 400 | `return year % 4 == 0 && year % 100 != 0;` | 2000 must be true |

For other functions, also try the edges of the input:

| Input | Try |
|---|---|
| A list or string | Empty, one element, all equal, the interesting element first and last |
| A number | 0, 1, a negative number, the limit, and one step past the limit |
| Text with separators | None, one at each end, two in a row |

### A table of cases

A `struct` groups values under one name. Here each `Case` holds an input and the answer you expect. A new case is one new line in the table.

```cpp
#include <iostream>
#include <vector>

bool is_leap(int year) {
    if (year % 400 == 0) return true;
    if (year % 100 == 0) return false;
    return year % 4 == 0;
}

struct Case {
    int year;
    bool want;
};

int main() {
    const std::vector<Case> cases{
        {2024, true},
        {2023, false},
        {2022, false},
        {1900, false},
        {2000, true},
    };
    int failures = 0;
    for (const Case& c : cases) {
        if (is_leap(c.year) != c.want) {
            std::cerr << "is_leap(" << c.year << ") is wrong\n";
            ++failures;
        }
    }
    if (failures > 0) return 1;
    std::cout << "all tests passed\n";
}
```

This program prints `all tests passed`. When a case fails, it names the input and continues, so one run shows every failure. The return value 1 tells `ctest` that the test failed.

### Check the test

A test that can't fail proves nothing. Before you trust a new one, break the code on purpose and watch the test fail. Then undo the change. This is **mutation testing** by hand.

Test the correct behavior too. A test that rejects good code wastes everyone's time and is soon ignored.

### Tools

| Tool | Use it for |
|---|---|
| `assert(x == 3);` | Short examples and conditions that must always hold. It stops at the first failure and disappears with `-DNDEBUG`. |
| Your own check, as above | Small programs without dependencies |
| GoogleTest, Catch2 or doctest | Projects: they show both values, run single tests and work with `ctest` |

A test can also receive the function it checks. In `bool passes(bool (*f)(int))`, the parameter `f` is a **function pointer**: it accepts any function that takes an `int` and returns a `bool`. You call it like any function, `f(2024)`. The next lab uses this to run your test against several versions of the same function.

### Practice

1. Replace the body of `is_leap` with each line from the middle column of the first table. Each time, the program names at least one year. Undo the change.
2. Remove `{2000, true}` and use the third wrong version again. All tests pass, although the function is wrong.
3. List the cases you would need for `count_even` from chapter 2, and name the mistake that each one catches.

**Further reading:** [GoogleTest primer](https://google.github.io/googletest/primer.html), [Catch2 tutorial](https://github.com/catchorg/Catch2/blob/devel/docs/tutorial.md)

## Write tests that catch planted bugs
id: catch_bugs
difficulty: medium
minutes: 18
concepts: testing, edge cases, function pointers, mutation testing, specifications

This time you write the test, and the grader runs it against good and bad code. The function under test splits a line into fields:

`std::vector<std::string> split(const std::string& line, char sep)`

- It returns the pieces between separators, in order. There is always one more piece than there are separators.
- Pieces can be empty: `split("a,,b,", ',')` gives `{"a", "", "b", ""}`.
- `split("", ',')` gives one empty piece.
- Nothing else is changed: spaces stay, and only `sep` separates.

Write `bool passes(Split split)`, which calls `split` with inputs you choose and returns `true` when every result is right. The grader calls it with a correct version, where it must return `true`, and with eight versions that each have one bug, where it must return `false`. None of them crashes or loops forever.

### Hints
- For each sentence of the description, ask: what would code look like that ignores it? Add an input on which that code gives a different answer.
- Compare whole vectors: `split("a,b", ',') == std::vector<std::string>{"a", "b"}`.
- Try another separator, separators at both ends and in a row, spaces around pieces, and more than two pieces.

### Starter
```cpp
#include <string>
#include <vector>

using Split = std::vector<std::string> (*)(const std::string& line, char sep);   // a pointer to a function

bool passes(Split split) {
    return split("a,b", ',') == std::vector<std::string>{"a", "b"};
}
```

### Solution
```cpp
#include <string>
#include <vector>

using Split = std::vector<std::string> (*)(const std::string& line, char sep);   // a pointer to a function

bool passes(Split split) {
    struct Case {
        std::string line;
        char sep;
        std::vector<std::string> want;
    };
    const std::vector<Case> cases{
        {"a,b", ',', {"a", "b"}},
        {"", ',', {""}},
        {",", ',', {"", ""}},
        {"a,,b,", ',', {"a", "", "b", ""}},
        {",x", ',', {"", "x"}},
        {"one", ',', {"one"}},
        {"a:b,c:d", ':', {"a", "b,c", "d"}},
        {" a , b ", ',', {" a ", " b "}},
        {"x,y,x,y", ',', {"x", "y", "x", "y"}},
        {"1,2,3,4,5,6,7,8,9,10", ',', {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10"}},
    };
    for (const Case& c : cases) {
        if (split(c.line, c.sep) != c.want) return false;
    }
    return true;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(version):
    """Version 0 and 9 are correct, 1 to 8 have a bug each."""
    return "accepted" if version in (0, 9) else "rejected"


def cases():
    return [{"version": v, "_name": "a correct version" if v in (0, 9) else f"planted bug {v}"} for v in range(10)]


def build():
    return Problem(slug="catch_bugs", title="Write tests that catch planted bugs", difficulty="medium",
                   summary="testing, edge cases, function pointers, mutation testing, specifications",
                   params=["version"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <set>
#include <sstream>
#include "gym_io.hpp"
#include "solution.cpp"

using Pieces = std::vector<std::string>;

Pieces good(const std::string& line, char sep) {
    Pieces out(1);
    for (char c : line) {
        if (c == sep) out.emplace_back();
        else out.back() += c;
    }
    return out;
}
Pieces good_find(const std::string& line, char sep) {
    Pieces out;
    std::size_t from = 0;
    for (std::size_t at; (at = line.find(sep, from)) != std::string::npos; from = at + 1) out.push_back(line.substr(from, at - from));
    out.push_back(line.substr(from));
    return out;
}
Pieces drops_last_empty(const std::string& line, char sep) {
    Pieces out = good(line, sep);
    if (out.size() > 1 && out.back().empty()) out.pop_back();
    return out;
}
Pieces nothing_for_empty(const std::string& line, char sep) { return line.empty() ? Pieces{} : good(line, sep); }
Pieces merges_separators(const std::string& line, char sep) {
    Pieces out;
    std::string all = good(line, sep).front();
    out.push_back(all);
    Pieces rest = good(line, sep);
    for (std::size_t i = 1; i < rest.size(); ++i)
        if (!rest[i].empty() || i + 1 == rest.size()) out.push_back(rest[i]);
    return out;
}
Pieces only_commas(const std::string& line, char) { return good(line, ','); }
Pieces trims(const std::string& line, char sep) {
    Pieces out = good(line, sep);
    for (auto& p : out) {
        while (!p.empty() && p.back() == ' ') p.pop_back();
        p.erase(0, p.find_first_not_of(' ') == std::string::npos ? 0 : p.find_first_not_of(' '));
    }
    return out;
}
Pieces first_only(const std::string& line, char sep) {
    auto at = line.find(sep);
    if (at == std::string::npos) return {line};
    return {line.substr(0, at), line.substr(at + 1)};
}
Pieces drops_first_empty(const std::string& line, char sep) {
    Pieces out = good(line, sep);
    if (out.size() > 1 && out.front().empty()) out.erase(out.begin());
    return out;
}
Pieces no_repeats(const std::string& line, char sep) {
    Pieces out;
    std::set<std::string> seen;
    for (auto& p : good(line, sep)) if (p.empty() || seen.insert(p).second) out.push_back(p);
    return out;
}

int main() {
    return gym::serve([](const gym::Json& args) {
        const Split versions[] = {good, drops_last_empty, nothing_for_empty, merges_separators, only_commas,
                                  trims, first_only, drops_first_empty, no_repeats, good_find};
        auto version = gym::as<std::size_t>(args[0]);
        return gym::timed([&] { return std::string(passes(versions[version]) ? "accepted" : "rejected"); });
    });
}
```

### Editorial
A table of cases keeps the test readable: adding an input is one line, and the loop is written once. Each row exists to reject some plausible mistake:

| Planted bug | Caught by |
|---|---|
| the empty last piece is dropped (what `std::getline(in, piece, sep)` does) | `"a,,b,"` |
| an empty line gives no pieces | `""` |
| separators in a row count as one (what `in >> word` does with spaces) | `"a,,b,"` |
| `','` is hard-coded | `':'` with a comma inside a piece |
| pieces are trimmed | `" a , b "` |
| only the first separator splits | three pieces or more |
| the empty first piece is dropped | `",x"` |
| repeated pieces are removed | `"x,y,x,y"` |

Running your tests against deliberately broken code is called **mutation testing**, and it answers a question coverage can't: a test that runs every line but checks little still lets the bugs through. Tools such as Mull make the mutants for you. The cheap version works anywhere: before you trust a new test, break the code on purpose and watch the test fail.

The correct version matters as much. A test that rejects good code, say because it expects `split("", ',')` to be empty, gets ignored or deleted.

## Find a bug with a debugger
id: cpp_debugger
minutes: 9
summary: Stop a program where it goes wrong, look at its variables, and walk the call stack with gdb.
concepts: gdb, breakpoints, backtrace, watchpoints, unsigned wraparound

**Goal:** stop a running program at the interesting moment and see how it got there. You need `size_t` arithmetic from chapter 1.

A test tells you that an answer is wrong. It doesn't tell you why. You could add output lines, rebuild, read them and add more. A **debugger** stops the program at a line you choose and shows every variable, without changing the code.

**Local experiment** · This function averages the last `window` values. Save the program as `avg.cpp`. You need `gdb`, or `lldb` on macOS.

```cpp
#include <iostream>
#include <vector>

double average(const std::vector<int>& v, std::size_t window) {
    int sum = 0;
    for (std::size_t i = v.size() - window; i < v.size(); ++i) sum += v[i];
    return static_cast<double>(sum) / static_cast<double>(window);
}

int main() {
    std::vector<int> latencies{12, 15, 11};
    std::cout << average(latencies, 2) << '\n';
    std::cout << average(latencies, 5) << '\n';
}
```

The first line it writes is `13`, which is right. The second is `0`, although the average of positive numbers can't be 0. The compiler gives no warning, and the sanitizers report nothing.

### One debugging session

Build with `-g` for line numbers and `-O0` to turn optimization off, so that every variable stays visible. The first call is fine, so stop only when `window` is too large:

```text
$ g++ -std=c++20 -g -O0 avg.cpp -o avg && gdb ./avg
(gdb) break average if window > v.size()
(gdb) run
Breakpoint 1, average (v=std::vector of length 3, ... window=5) at avg.cpp:5
(gdb) bt
#0  average (v=std::vector of length 3, ... window=5) at avg.cpp:5
#1  main () at avg.cpp:13
(gdb) next
6	    for (std::size_t i = v.size() - window; i < v.size(); ++i) sum += v[i];
(gdb) next
7	    return static_cast<double>(sum) / static_cast<double>(window);
(gdb) print v.size() - window
$1 = 18446744073709551614
```

1. `bt` shows the **call stack**: `average` was called from line 13 of `main`.
2. `next` runs line 5 and stops before line 6. The second `next` goes straight to line 7, so the loop never ran.
3. `print` shows why. `3 - 5` in an unsigned type wraps around to a huge number, so `i < v.size()` is false from the start.

The fix is to limit the window first: `if (window > v.size()) window = v.size();`. An empty vector then needs its own answer, because it would divide by 0.

### The commands you need

| Command | Does |
|---|---|
| `break file.cpp:42`, `break f if x > 9` | Stop at a line, or in a function when a condition holds |
| `run`, `continue` | Start the program; go on to the next stop |
| `next`, `step`, `finish` | Run one line; also enter the functions it calls; run until this function returns |
| `print expr`, `info locals` | Show a value; show all local variables |
| `bt`, `up`, `down` | Show the call stack; move to the caller; move back |
| `watch sum` | Stop when the variable changes, and show the old and new values |

A program that crashes stops in gdb by itself. Type `run`, then `bt`. Look at the first line that names your own file, and use `up` to see who passed the bad value.

`lldb` has the same `run`, `next`, `step`, `finish`, `print`, `bt` and `up`. It writes conditions as `breakpoint set --name average --condition 'window > 3'`. VS Code and CLion use the same debuggers with buttons.

### Which tool first?

| Symptom | Start with |
|---|---|
| It doesn't compile or link | The first error message |
| It crashes, or gives different answers on each run | The sanitizers |
| The answer is always wrong in the same way | The smallest input that shows it, then the debugger |
| It fails only on a server, or only sometimes | Lines written to a log, because you can't stop the program there |

When you have found the bug, add the input that showed it to your tests. The same mistake can then never return unnoticed.

### Practice

1. Repeat the session above. After `bt`, type `up` and then `info locals` to see `latencies` in `main`.
2. Start again with `break average`, `run`, `next` and `watch sum`. Each `continue` stops when `sum` changes, first from 0 to 15 and then from 15 to 26.
3. Add the fix, and return 0 for an empty vector. The second line becomes `12.6667`.

**Further reading:** [gdb manual](https://sourceware.org/gdb/current/onlinedocs/gdb.html/), [lldb commands for gdb users](https://lldb.llvm.org/use/map.html)

## Chapter 3 review
id: cpp_build_review
minutes: 5
summary: Files, builds, tests and debugging on one page, and a routine for repairing code you didn't write.
concepts: review, choosing a tool, reproducing a bug, regression tests

**Goal:** choose the right tool for a problem without being told. In the next lab you repair a function that someone else wrote.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Call a function from another file | A declaration in a header, one definition in a `.cpp` | Is the `.cpp` part of the build? |
| Hide a helper | An unnamed namespace in the `.cpp` | |
| Build the program and its tests | A CMake library, linked to both | Is there a debug build with sanitizers? |
| Understand a compiler error | The first `error:`, and the line before it | Did you compile again after the first fix? |
| Find an access outside a list, or an overflow | Sanitizers | Does a test reach that line? |
| Find a wrong result | A small failing input, then a debugger | Do you know the right answer for it? |
| Keep a bug from returning | A test case with that input | Did it fail before the fix? |

### Repair code you didn't write

1. **Read the description, then the code.** Note what each line assumes, such as "the list isn't empty".
2. **Find an input that fails.** Start with the edges: empty, one element, too short, not an exact multiple, negative, very large.
3. **Fix one cause and run all your cases again.** One wrong result can have two causes, and a fix can uncover the next bug.
4. **Change as little as you can.** Someone has to review the difference.

A list of small cases with known answers saves time here. Write it before the first change.

## Repair the chart's averages
id: repair_averages
difficulty: medium
minutes: 18
summary: Find and fix the bugs in a function that averages samples in groups.
concepts: mixed practice

A monitoring page draws one point for every `size` samples. The function behind it has been in use for a year, and users report four problems:

- The newest samples are sometimes missing from the chart.
- A server that has just started crashes the page.
- Negative temperatures give absurd values.
- Large byte counts give wrong averages.

Repair `std::vector<double> solve(const std::vector<int>& samples, int size)`. It splits `samples` into groups of `size` and returns the average of each group, in order. If samples are left over at the end, they form a last, smaller group. `size` is at least 1, and `samples` may be empty.

| `samples` | `size` | Returns |
|---|---|---|
| `{1, 2, 3, 6}` | 2 | `{1.5, 4.5}` |
| `{10, 20, 40}` | 2 | `{15, 40}` |
| `{-3, -4}` | 2 | `{-3.5}` |
| `{7}` | 5 | `{7}` |
| `{}` | 3 | `{}` |

You can edit the code or replace it. Every sample is a valid `int`, but the sum of a group may not fit in one.

### Hints
- Try each row of the table on the starter code. Which rows fail, and does the program crash or give a wrong number?
- `samples.size() - size` is unsigned. What is it when there are fewer samples than `size`?
- In `mean`, look at the type on each side of the division. Then ask what the largest possible sum is.

### Starter
```cpp
#include <vector>

// Average of samples[from] up to, but not including, samples[to].
double mean(const std::vector<int>& samples, std::size_t from, std::size_t to) {
    int sum = 0;
    for (std::size_t i = from; i < to; ++i) sum += samples[i];
    return sum / (to - from);
}

std::vector<double> solve(const std::vector<int>& samples, int size) {
    std::vector<double> averages;
    for (std::size_t from = 0; from <= samples.size() - size; from += size) {
        averages.push_back(mean(samples, from, from + size));
    }
    return averages;
}
```

### Solution
```cpp
#include <algorithm>
#include <vector>

// Average of samples[from] up to, but not including, samples[to].
double mean(const std::vector<int>& samples, std::size_t from, std::size_t to) {
    long long sum = 0;
    for (std::size_t i = from; i < to; ++i) sum += samples[i];
    return static_cast<double>(sum) / static_cast<double>(to - from);
}

std::vector<double> solve(const std::vector<int>& samples, int size) {
    const std::size_t step = static_cast<std::size_t>(size);
    std::vector<double> averages;
    for (std::size_t from = 0; from < samples.size(); from += step) {
        averages.push_back(mean(samples, from, std::min(from + step, samples.size())));
    }
    return averages;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

BIG = 2**31 - 1


def reference(samples, size):
    groups = [samples[i:i + size] for i in range(0, len(samples), size)]
    return [sum(group) / len(group) for group in groups]


CASES = [
    [[1, 2, 3, 6], 2],
    [[10, 20, 40], 2],
    [[-3, -4], 2],
    [[7], 5],
    [[], 3],
    [[], 1],
    [[4, -5, 6], 1],
    [[1, 2], 2],
    [[1, 2, 4], 4],
    [[BIG, BIG, BIG], 3],
    [[-BIG - 1, -BIG - 1], 2],
    [[BIG, BIG, 1], 2],
    [[5, 6], BIG],
    [[-1, 0, 0, -1, -1], 3],
]


def cases():
    rng = random.Random(9)
    out = [{"samples": samples, "size": size} for samples, size in CASES]
    for limit in (10, 1000, BIG):
        for _ in range(8):
            samples = [rng.randint(-limit, limit) for _ in range(rng.randrange(0, 30))]
            out.append({"samples": samples, "size": rng.randrange(1, 9)})
    return out


def build():
    return Problem(slug='repair_averages', title="Repair the chart's averages", difficulty='medium',
                   summary='mixed practice', params=['samples', 'size'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto samples = gym::as<std::vector<int>>(args[0]);
        auto size = gym::as<int>(args[1]);
        return gym::timed([&] { return solve(samples, size); });
    });
}
```

### Editorial
Four bugs, and each one shows up in a different way:

| Report | Cause | What finds it |
|---|---|---|
| Newest samples missing | `from <= samples.size() - size` stops before an incomplete group | A test whose length isn't a multiple of `size` |
| A new server crashes the page | With fewer samples than `size`, the unsigned subtraction wraps around, so the loop reads outside the vector | A sanitizer, once a test has a short list |
| Negative values are absurd | `sum / (to - from)` divides an `int` by an unsigned number, which turns a negative sum into a huge one | A test with a negative sum |
| Large values are wrong | `int sum` overflows | The undefined-behavior sanitizer, once a test has large values |

None of them produces a warning with `-Wall -Wextra`. The third line also hides a second mistake: for positive numbers the division drops the fraction, so `{1, 2}` gave 1. Converting both sides to `double` fixes both.

The loop condition `from < samples.size()` contains no subtraction, so it can't wrap around, and it is right for an empty vector without a special case. `std::min` ends the last group at the last sample. Without it, you can write `if (to > samples.size()) to = samples.size();`.

`long long` is needed for the sum, not for the samples. Two `int` values near the limit already add up to more than an `int` can hold.

# 4 · Strings and text
Search, slice, split, convert and format text with std::string and streams.

## Build and change strings
id: cpp_strings
minutes: 8
summary: Join, compare and edit strings, change case safely, and know what size() counts.
concepts: std::string, append, erase, replace, comparison, cctype, UTF-8

**Goal:** build text from parts and edit it in place. You need strings and characters from chapter 1.

A user signs up as `Ana@Example.com` and later logs in as `ana@example.com`. The two strings differ, so your program creates a second account. Most programs clean, compare and join text like this all day. `std::string` has the tools, and a few of them have traps.

### Build and compare

A `std::string` owns its characters. Copying the string copies the text, and the string grows when you add to it.

| Write | Result for `s = "disk"` | Watch for |
|---|---|---|
| `s + "/sda"` | A new string, `"disk/sda"` | At least one side must be a `std::string`: `"a" + "b"` doesn't compile |
| `s += "s"` | `s` becomes `"disks"` | |
| `s == "disk"` | `true` | Upper and lower case differ |
| `s < "tape"` | `true` | The order follows character codes, so `"Z" < "a"` and `"10" < "9"` |
| `s.front()`, `s.back()` | `'d'`, `'k'` | Undefined behavior for an empty string |
| `s.starts_with("di")`, `s.ends_with("sk")` | `true`, `true` | Needs C++20 |

### Edit in place

Positions count from 0, as in a vector.

| Write | Effect on `s = "disk"` |
|---|---|
| `s.insert(0, "my ")` | `"my disk"`: inserts before position 0 |
| `s.erase(1, 2)` | `"dk"`: removes 2 characters from position 1 |
| `s.erase(1)` | `"d"`: removes everything from position 1 |
| `s.replace(0, 1, "r")` | `"risk"`: replaces 1 character from position 0 |
| `s.append(3, '.')` | `"disk..."`: adds 3 copies of a character |
| `s.pop_back()` | `"dis"`: removes the last character. The string must not be empty. |
| `s.clear()` | `""` |

A position beyond the end throws an error that stops the program. Chapter 16 shows how to handle such errors.

Prefer adding at the end. `s.insert(0, x)` has to move every character, so building a long text from the front takes time that grows with the square of its length.

### Characters or bytes?

`size()` and `s[i]` work with bytes. In UTF-8, the usual encoding, English letters and digits take one byte each, and `é` takes two. `"café"` therefore has size 5. Cutting, comparing and joining whole UTF-8 strings is safe. Taking the string apart byte by byte, or changing case, is only right for ASCII.

### The complete program

```cpp
#include <cassert>
#include <cctype>
#include <iostream>
#include <string>

// Lower-cases ASCII letters. s is a copy, so the caller's string stays the same.
std::string to_lower(std::string s) {
    for (char& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

// "/data" and "log.txt" become "/data/log.txt", with exactly one slash between them.
std::string join_path(std::string dir, const std::string& file) {
    if (dir.empty() || dir.back() != '/') dir += '/';
    return dir + file;
}

int main() {
    assert(to_lower("Ana@Example.com") == to_lower("ana@example.com"));

    assert(join_path("/data", "log.txt") == "/data/log.txt");
    assert(join_path("/data/", "log.txt") == "/data/log.txt");

    std::string s = "disk";
    s.replace(0, 1, "r");
    s.insert(0, "low ");
    s.append(2, '!');
    s.pop_back();
    assert(s == "low risk!");
    assert(s.starts_with("low"));

    assert(std::string("10") < std::string("9"));   // compares text, not numbers
    std::cout << join_path("/var/log", to_lower("SYS.LOG")) << '\n';
}
```

This program prints `/var/log/sys.log`. Both functions take a string that they change, so they take it by value and work on their own copy.

### Practice

1. In `join_path`, remove `dir.empty() ||` and call `join_path("", "log.txt")`. Reading `back()` of an empty string is undefined behavior: the program may seem to work. Undo it.
2. Remove `&` from `char& c`. The first check fails, because the loop changes copies. Undo it.
3. Write `std::string repeat(const std::string& s, int times)`. Check it with 0, 1 and 3 repetitions.

**Further reading:** [`std::string`](https://en.cppreference.com/w/cpp/string/basic_string)

## Numbers as text
id: cpp_number_text
minutes: 8
summary: Turn numbers into aligned text with string streams, and text into numbers.
concepts: to_string, ostringstream, iomanip, setw, setfill, stoi, stod

**Goal:** control how a number looks as text: width, padding and decimals. You need string building from the previous lesson.

A report lists 12.3456 ms as `12.345600` and 9 minutes past 8 as `8:9`. The numbers are right, but nobody wants to read them. You need two decimals in one place and a leading zero in the other.

### From a number to text

| You need | Write | Result |
|---|---|---|
| A plain whole number | `std::to_string(42)` | `"42"` |
| A decimal number, no control | `std::to_string(2.5)` | `"2.500000"`: normally six decimals |
| Width, padding or decimals | A string stream, below | |

A **stream** is something you write values to with `<<`. `std::cout` is a stream that ends on the screen. `std::ostringstream` from `<sstream>` collects the same output in a string:

```cpp
std::ostringstream out;
out << "p99 " << 12;
std::string text = out.str();   // "p99 12"
```

### Formatting instructions

You write these into the stream before the value. They come from `<iomanip>` and `<ios>`.

| Write | Effect | Lasts for |
|---|---|---|
| `std::setw(8)` | At least 8 characters wide. A longer value isn't cut. | **The next value only** |
| `std::setfill('0')` | Fills the width with `0` instead of a space | Until changed |
| `std::left`, `std::right` | Aligns within the width. Right is the default. | Until changed |
| `std::fixed` | Decimals instead of scientific notation | Until changed |
| `std::setprecision(2)` | With `std::fixed`: 2 decimals, rounded | Until changed |

Most mistakes come from the last column. Repeat `setw` for each value. Because the others stay switched on, format into a string stream of your own rather than change `std::cout` for the rest of the program.

### From text to a number

| Write | Result | Watch for |
|---|---|---|
| `std::stoi("42")` | The `int` 42 | Text without a number at the start stops the program with an error |
| `std::stoll("42")` | A `long long` | |
| `std::stod("2.5")` | The `double` 2.5 | |

All three skip leading spaces and ignore whatever follows the number, so `std::stoi("17 apples")` is 17. They fit text that your own program wrote. Check input from users by hand, as in chapter 2.

### The complete program

```cpp
#include <cassert>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

// 8 and 9 become "8:09".
std::string clock_text(int hours, int minutes) {
    std::ostringstream out;
    out << hours << ':' << std::setfill('0') << std::setw(2) << minutes;
    return out.str();
}

// A name in 8 columns, then a time with two decimals in 9 columns.
std::string report_line(const std::string& name, double ms) {
    std::ostringstream out;
    out << std::left << std::setw(8) << name
        << std::right << std::setw(9) << std::fixed << std::setprecision(2) << ms;
    return out.str();
}

int main() {
    assert(clock_text(8, 9) == "8:09");
    assert(clock_text(23, 45) == "23:45");

    assert(report_line("p50", 3.0) == "p50          3.00");
    assert(report_line("p99", 12.3456) == "p99         12.35");
    assert(report_line("p99", 12.3456).size() == 17);

    assert(std::to_string(2.5) == "2.500000");
    assert(std::stoi("17 apples") == 17);
    assert(std::stod("2.5") == 2.5);

    std::cout << clock_text(8, 9) << '\n';
}
```

This program prints `8:09`.

### Practice

1. In `clock_text`, move `std::setw(2)` in front of `hours`. The result is `" 8:9"`: the hour is filled with a space, because `setfill` comes later, and the minutes have no width. Undo it.
2. Remove `std::fixed`. `setprecision(2)` now means two digits in total, so 12.3456 becomes `12`. Undo it.
3. Write `std::string money(int cents)`, which turns 1999 into `"19.99"` and 5 into `"0.05"`. Use `/` and `%`, not a `double`.

**Further reading:** [`<iomanip>`](https://en.cppreference.com/w/cpp/header/iomanip), [`std::to_string`](https://en.cppreference.com/w/cpp/string/basic_string/to_string)

## Format a duration
id: format_duration
difficulty: easy
minutes: 12
concepts: std::string, ostringstream, iomanip, integer division

Log lines print durations as `H:MM:SS.mmm`. Write `std::string solve(long long ms)`:

- Hours are not padded and may exceed 24. Minutes and seconds have two digits, milliseconds three.
- A negative duration gets a leading `-` and is otherwise formatted like its absolute value.

`3723004` gives `"1:02:03.004"`. `-1500` gives `"-0:00:01.500"`. `0` gives `"0:00:00.000"`.

### Hints
- `std::ostringstream out; out << std::setw(2) << std::setfill('0') << m;` pads one field. `setw` applies only to the next value.
- `-ms` overflows for `LLONG_MIN`. Convert to `unsigned long long` first: `0ULL - static_cast<unsigned long long>(ms)`.

### Starter
```cpp
#include <string>

std::string solve(long long ms) {
    return "";
}
```

### Solution
```cpp
#include <iomanip>
#include <sstream>
#include <string>

std::string solve(long long ms) {
    unsigned long long a = ms < 0 ? 0ULL - static_cast<unsigned long long>(ms) : ms;
    std::ostringstream out;
    if (ms < 0) out << '-';
    out << a / 3600000 << ':' << std::setfill('0')
        << std::setw(2) << a / 60000 % 60 << ':'
        << std::setw(2) << a / 1000 % 60 << '.'
        << std::setw(3) << a % 1000;
    return out.str();
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(ms):
    a = abs(ms)
    return f"{'-' if ms < 0 else ''}{a // 3600000}:{a // 60000 % 60:02d}:{a // 1000 % 60:02d}.{a % 1000:03d}"

CASES = [
        [3723004],
        [-1500],
        [0],
        [59999],
        [3600000],
        [-1],
        [360000000],
        [9223372036854775807],
        [-9223372036854775808],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['ms'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='format_duration', title='Format a duration', difficulty='easy',
                   summary='std::string, ostringstream, iomanip, integer division', params=['ms'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto ms = gym::as<long long>(args[0]);
        return gym::timed([&] { return solve(ms); });
    });
}
```

### Editorial
Integer division and `%` split the value; `setfill` sticks while `setw` resets after each value, so it is repeated. Taking the absolute value with `std::abs` or `-ms` is undefined for the most negative `long long`; doing it in unsigned arithmetic is defined and exact.

## Find, cut and split
id: cpp_find
minutes: 9
summary: Search a string with find and rfind, cut it with substr, trim it, and split it on a separator.
concepts: std::string::find, npos, substr, trim, splitting

**Goal:** take a string apart at the characters that matter. You need positions and `size_t` from earlier chapters.

Your program gets `admin@db:5432` from a settings file and needs the user, the host and the port. Going through it character by character works, but you can say it more directly: find the `@`, find the `:`, take what is between them.

### Find a position, then cut

<figure class="diagram">
<svg role="img" aria-label="The string admin@db:5432 with indexes 0 to 12; the at sign is at 5 and the colon at 8, so the host is the two characters between them" viewBox="0 0 480 96" width="480" style="max-width:100%" text-anchor="middle">
<rect x="32" y="28" width="32" height="32" class="d-a"/><text x="48" y="49" class="d-text">a</text><text x="48" y="20" class="d-muted">0</text>
<rect x="64" y="28" width="32" height="32" class="d-a"/><text x="80" y="49" class="d-text">d</text><text x="80" y="20" class="d-muted">1</text>
<rect x="96" y="28" width="32" height="32" class="d-a"/><text x="112" y="49" class="d-text">m</text><text x="112" y="20" class="d-muted">2</text>
<rect x="128" y="28" width="32" height="32" class="d-a"/><text x="144" y="49" class="d-text">i</text><text x="144" y="20" class="d-muted">3</text>
<rect x="160" y="28" width="32" height="32" class="d-a"/><text x="176" y="49" class="d-text">n</text><text x="176" y="20" class="d-muted">4</text>
<rect x="192" y="28" width="32" height="32" class="d-c"/><text x="208" y="49" class="d-text">@</text><text x="208" y="20" class="d-muted">5</text>
<rect x="224" y="28" width="32" height="32" class="d-b"/><text x="240" y="49" class="d-text">d</text><text x="240" y="20" class="d-muted">6</text>
<rect x="256" y="28" width="32" height="32" class="d-b"/><text x="272" y="49" class="d-text">b</text><text x="272" y="20" class="d-muted">7</text>
<rect x="288" y="28" width="32" height="32" class="d-c"/><text x="304" y="49" class="d-text">:</text><text x="304" y="20" class="d-muted">8</text>
<rect x="320" y="28" width="32" height="32" class="d-a"/><text x="336" y="49" class="d-text">5</text><text x="336" y="20" class="d-muted">9</text>
<rect x="352" y="28" width="32" height="32" class="d-a"/><text x="368" y="49" class="d-text">4</text><text x="368" y="20" class="d-muted">10</text>
<rect x="384" y="28" width="32" height="32" class="d-a"/><text x="400" y="49" class="d-text">3</text><text x="400" y="20" class="d-muted">11</text>
<rect x="416" y="28" width="32" height="32" class="d-a"/><text x="432" y="49" class="d-text">2</text><text x="432" y="20" class="d-muted">12</text>
<text x="112" y="82" class="d-text">user</text><text x="208" y="82" class="d-text d-bold">at</text><text x="256" y="82" class="d-text">host</text><text x="304" y="82" class="d-text d-bold">colon</text><text x="400" y="82" class="d-text">port</text>
</svg>
<figcaption>The host starts at <code>at + 1</code> and has <code>colon - at - 1</code> characters: 8 - 5 - 1 = 2.</figcaption>
</figure>

| Write | Result for `s = "admin@db:5432"` | Watch for |
|---|---|---|
| `s.find('@')` | 5, the first match | You can also search for a string: `s.find("db")` |
| `s.find('d', 2)` | 6, searching from index 2 | |
| `s.rfind(':')` | 8, the last match | |
| `s.find('#')` | `std::string::npos`: not found | It isn't -1 or `false`. Compare with `npos`. |
| `s.find_first_not_of("adm")` | 3, the first character that isn't `a`, `d` or `m` | `find_last_not_of` searches from the end |
| `s.substr(6, 2)` | `"db"`: position, then **length** | The second argument isn't an end position |
| `s.substr(9)` | `"5432"`: to the end | A position after the end stops the program |

For the piece from index `a` up to, but not including, `b`, the length is `b - a`.

### Always check for `npos`

`std::string::npos` is the largest `std::size_t`. Adding 1 to it wraps around to 0. So `s.substr(s.find('#') + 1)` returns the whole string when there is no `#`, without any error. Save the position, compare it with `npos`, and only then use it.

### Split on a separator

Remember where the current piece starts. Find the next separator from there, take the piece, and continue after the separator. When there is no separator left, the last piece runs to the end.

Decide what an empty piece means before you write the loop. In the path `/users//42` you probably want to skip it. In the line `a,,b` it is a field without a value, and dropping it moves every later field.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

// Keeps empty pieces: "a,,b" has three.
std::vector<std::string> split(const std::string& s, char sep) {
    std::vector<std::string> pieces;
    std::size_t start = 0;
    while (true) {
        std::size_t end = s.find(sep, start);
        if (end == std::string::npos) {
            pieces.push_back(s.substr(start));       // the last piece
            return pieces;
        }
        pieces.push_back(s.substr(start, end - start));
        start = end + 1;
    }
}

// Removes spaces and tabs at both ends.
std::string trim(const std::string& s) {
    std::size_t first = s.find_first_not_of(" \t");
    if (first == std::string::npos) return "";       // nothing but spaces
    std::size_t last = s.find_last_not_of(" \t");
    return s.substr(first, last - first + 1);
}

int main() {
    std::string s = "admin@db:5432";
    std::size_t at = s.find('@');
    std::size_t colon = s.rfind(':');
    assert(at != std::string::npos && colon != std::string::npos);
    assert(s.substr(0, at) == "admin");
    assert(s.substr(at + 1, colon - at - 1) == "db");
    assert(s.substr(colon + 1) == "5432");

    std::vector<std::string> fields = split("a,,b,", ',');
    assert(fields.size() == 4);
    assert(fields[1].empty() && fields[3].empty());
    assert(split("", ',').size() == 1);

    assert(trim("  two words\t") == "two words");
    assert(trim("   ") == "");

    std::cout << fields.size() << ' ' << trim(split("x; y ;z", ';')[1]) << '\n';
}
```

This program prints `4 y`. In `split`, `start` can be equal to `s.size()` after a final separator. `find` then returns `npos`, and `substr(s.size())` is an empty string, so the last empty piece needs no special case.

### Practice

1. In `split`, change `end - start` to `end`. The check on `fields[1]` fails, because the second argument of `substr` is a length. Undo it.
2. Search for `'#'` instead of `'@'`. The first `assert` stops the program. Without it, `at + 1` would be 0 and the host would be wrong. Undo it.
3. Write `std::string file_ending(const std::string& name)`: `"txt"` for `"notes.old.txt"` and `""` for `"README"`.

**Further reading:** [`find`](https://en.cppreference.com/w/cpp/string/basic_string/find), [`substr`](https://en.cppreference.com/w/cpp/string/basic_string/substr)

## Read a URL query parameter
id: query_param
difficulty: easy
minutes: 12
concepts: find, substr, std::string, npos

Return the value of query parameter `key` in `url`, or `"-"` if it isn't there.

- Everything from the first `#` on is the fragment, not part of the query. The query is what follows the first `?` before it.
- Parameters are separated by `&`; each is `name=value` or just `name` (empty value).
- Names must match exactly. If a name appears several times, return the first value.
- Don't decode `%` escapes or `+`.

`("/search?q=gpu&page=2", "page")` gives `"2"`. `("/a?debug&x=1", "debug")` gives `""`. `("/a?x=1#y=2", "y")` gives `"-"`. `("/a?xy=1&x=2", "x")` gives `"2"`.

### Hints
- Cut the query out first: `find('?')`, then `find('#', start)`; both can be `npos`.
- Then walk it with `find('&', pos)`. Split each piece at its first `=`.

### Starter
```cpp
#include <string>

std::string solve(const std::string& url, const std::string& key) {
    return "-";
}
```

### Solution
```cpp
#include <string>

std::string solve(const std::string& url, const std::string& key) {
    std::size_t end = url.find('#');                 // npos if there is no fragment
    std::size_t q = url.find('?');
    if (q == std::string::npos || q > end) return "-";
    std::string query = url.substr(q + 1, end == std::string::npos ? std::string::npos : end - q - 1);
    std::size_t pos = 0;
    while (pos <= query.size()) {
        std::size_t amp = query.find('&', pos);
        if (amp == std::string::npos) amp = query.size();
        std::string part = query.substr(pos, amp - pos);
        std::size_t eq = part.find('=');
        std::string name = part.substr(0, eq);
        if (name == key) return eq == std::string::npos ? "" : part.substr(eq + 1);
        pos = amp + 1;
    }
    return "-";
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(url, key):
    url = url.split("#", 1)[0]
    if "?" not in url:
        return "-"
    query = url.split("?", 1)[1]
    for part in query.split("&"):
        name, eq, value = part.partition("=")
        if name == key:
            return value
    return "-"

CASES = [
        ["/search?q=gpu&page=2", "page"],
        ["/search?q=gpu&page=2", "q"],
        ["/a?debug&x=1", "debug"],
        ["/a?x=1#y=2", "y"],
        ["/a?xy=1&x=2", "x"],
        ["/a?x=1&x=2", "x"],
        ["/a", "x"],
        ["/a?", ""],
        ["/a?=5", ""],
        ["/a?x=", "x"],
        ["/a?x=a=b", "x"],
        ["/a#?x=1", "x"],
        ["/a?k=1&&k2=2", "k2"],
        ["/a?k=%20+", "k"],
        ["/a?K=1", "k"],
        ["?x=1?y=2", "x"],
        ["/a?x=1&", "y"],
        ["/a?max=9&x=2", "x"],
        ["/a?x=1#top", "x"],
        ["/a?x=1#top&y=2", "y"],
]


def cases():
    return [dict(zip(['url', 'key'], c)) for c in CASES]


def build():
    return Problem(slug='query_param', title='Read a URL query parameter', difficulty='easy',
                   summary='find, substr, std::string, npos', params=['url', 'key'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto url = gym::as<std::string>(args[0]);
        auto key = gym::as<std::string>(args[1]);
        return gym::timed([&] { return solve(url, key); });
    });
}
```

### Editorial
Every `find` can return `npos`, and every `substr` length is computed from two positions, so most bugs are off-by-one or unchecked `npos`. Two details keep the loop short: `substr(0, npos)` means "to the end", so a piece without `=` is its own name; and looping while `pos <= query.size()` visits the empty piece after a trailing `&`, which matters for the key `""`. Matching `name == key` on the split name, not `find(key)` on the whole query, is what keeps `xy=1` from matching `x`. A `#` before the `?` starts the fragment, so `"/a#?x=1"` has no query: that is why the solution checks `q > end` (with no `#`, `end` is `npos`, larger than any index).

## Read words and lines
id: cpp_words
minutes: 8
summary: Read words, lines and numbers from a string stream, and build lines from words.
concepts: std::istringstream, operator>>, getline, string building

**Goal:** read text as words or lines instead of characters. You need string streams from *Numbers as text*.

People type two spaces, a tab, or a space at the end of a line. If you split on `' '`, you get empty words and tabs inside words. An input stream treats any run of spaces, tabs and line ends as one gap.

### Read from a string

`std::istringstream` from `<sstream>` reads from a string the way `std::cin` reads from the keyboard. `>>` takes the next value out of the stream.

| Write | Reads | At the end |
|---|---|---|
| `while (in >> word)` | One word at a time, skipping spaces, tabs and line ends | The condition is false when no word is left |
| `while (in >> number)` | One number at a time | Also false when the next word isn't a number |
| `while (std::getline(in, line))` | One line at a time, without the `\n` | An empty line gives `""`, and the loop goes on |
| `while (std::getline(in, field, ','))` | Up to the next comma | `"a,b,"` gives two fields: the empty last one is lost |

The read is the condition of the loop. It both reads a value and tells you whether that worked, so the body runs only for values that exist. A loop with `while (!in.eof())` often runs once too often, because the stream notices the end only when a read fails.

### Words or pieces?

| The text | Use |
|---|---|
| Words with any spaces between them | `in >> word` |
| Lines | `std::getline(in, line)` |
| Fields with a separator, where empty fields matter | `split` from the previous lesson |

### Join words

Put the separator before every word except the first. An empty result tells you that you are at the first word:

```cpp
for (const std::string& w : words) {
    if (!joined.empty()) joined += ' ';
    joined += w;
}
```

A loop that collects words into groups needs one more step at the end: the last group is still in your variable when the loop stops, so add it then. In the program below, `pairs` shows this.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

std::vector<std::string> words_of(const std::string& text) {
    std::istringstream in(text);
    std::vector<std::string> words;
    std::string word;
    while (in >> word) words.push_back(word);
    return words;
}

// Two words on each line. An odd last word gets a line of its own.
std::vector<std::string> pairs(const std::vector<std::string>& words) {
    std::vector<std::string> lines;
    std::string line;
    int count = 0;
    for (const std::string& w : words) {
        if (count == 2) {
            lines.push_back(line);
            line = "";
            count = 0;
        }
        if (count > 0) line += ' ';
        line += w;
        ++count;
    }
    if (count > 0) lines.push_back(line);         // the last line
    return lines;
}

int main() {
    std::vector<std::string> words = words_of("  ship\tthe\n\nfix   today ");
    assert(words.size() == 4);
    assert(words[1] == "the");
    assert(words_of("  \n ").empty());

    std::istringstream text("first\n\nthird\n");
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(text, line)) lines.push_back(line);
    assert(lines.size() == 3);
    assert(lines[1].empty());

    assert(pairs(words).size() == 2);
    assert(pairs({}).empty());
    std::cout << pairs(words)[0] << '|' << pairs(words)[1] << '\n';
}
```

This program prints `ship the|fix today`.

### Practice

1. Remove the line `if (count > 0) lines.push_back(line);`. The last line is missing, and the check on `pairs(words)` fails. Undo it.
2. Read `"10 20 x 30"` with `while (in >> number)`. The loop stops at `x` after two numbers, and `30` is never read.
3. Write `int longest_word(const std::string& text)`, which returns the length of the longest word, or 0 if there is none.

**Further reading:** [`std::getline`](https://en.cppreference.com/w/cpp/string/basic_string/getline), [`std::istringstream`](https://en.cppreference.com/w/cpp/io/basic_istringstream)

## Wrap text to a width
id: wrap_text
difficulty: medium
minutes: 15
concepts: istringstream, std::string, std::vector, greedy algorithm

A terminal UI wraps help text to the window. Split `text` into words (separated by any whitespace: spaces, tabs, newlines) and pack them greedily into lines of at most `width` characters, one space between words. A word longer than `width` goes on a line of its own, unbroken. Return the lines; no words means no lines.

`("the quick brown fox", 10)` gives `{"the quick", "brown fox"}`. `("  a\n\nbb  ", 1)` gives `{"a", "bb"}`.

The grader also sends a 2 MB text: build each line once, don't re-scan what you already placed.

### Hints
- `std::istringstream in(text); for (std::string w; in >> w;)` gives you the words.
- Keep the current line in a `std::string`. A word fits if `line.size() + 1 + w.size() <= width` (or the line is empty).

### Starter
```cpp
#include <string>
#include <vector>

std::vector<std::string> solve(const std::string& text, int width) {
    return {};
}
```

### Solution
```cpp
#include <sstream>
#include <string>
#include <vector>

std::vector<std::string> solve(const std::string& text, int width) {
    std::vector<std::string> lines;
    std::istringstream in(text);
    std::string line;
    for (std::string w; in >> w;) {
        if (line.empty()) {
            line = w;
        } else if (line.size() + 1 + w.size() <= static_cast<std::size_t>(width)) {
            line += ' ';
            line += w;
        } else {
            lines.push_back(line);
            line = w;
        }
    }
    if (!line.empty()) lines.push_back(line);
    return lines;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(text, width):
    lines, line = [], ""
    for w in text.split():
        if not line:
            line = w
        elif len(line) + 1 + len(w) <= width:
            line += " " + w
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def rand_text(seed, n):
    rng = random.Random(seed)
    words = ["".join(rng.choice("abcdefghij") for _ in range(rng.randrange(1, 12))) for _ in range(n)]
    seps = [rng.choice([" ", " ", " ", "  ", "\t", "\n"]) for _ in range(n)]
    return "".join(w + s for w, s in zip(words, seps))


def big():
    return {"text": rand_text(99, 330_000), "width": 80}


def extra():
    return [{"text": rand_text(s, 60), "width": w} for s, w in [(1, 20), (2, 7), (3, 1), (4, 40)]] + [
        {**big(), "_name": "2 MB of text"}]

CASES = [
        ["the quick brown fox", 10],
        ["  a\n\nbb  ", 1],
        ["", 5],
        ["   \t\n", 5],
        ["exactly ten", 11],
        ["exactly ten", 10],
        ["supercalifragilistic is long", 8],
        ["a b c d e f", 3],
        ["one", 3],
]


def cases():
    return [dict(zip(['text', 'width'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='wrap_text', title='Wrap text to a width', difficulty='medium',
                   summary='istringstream, std::string, std::vector, greedy algorithm', params=['text', 'width'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        auto width = gym::as<int>(args[1]);
        return gym::timed([&] { return solve(text, width); });
    });
}
```

### Editorial
Greedy packing is optimal for "fewest lines" and is what terminals and `fmt` do. `in >> w` handles every kind of whitespace and runs of it, so there is no empty-word case to special-case. `lines.push_back(line)` copies each finished line once. Chapter 11 shows how `std::move(line)` hands it over without a copy. Comparing `line.size() + 1 + w.size()` with `width` mixes `size_t` and `int`: cast `width` once, or the compiler warns about a signed/unsigned comparison.

## Format text with std::format
id: cpp_format
minutes: 8
summary: Type-safe formatting with placeholders: width, precision, alignment, and checks at compile time.
concepts: std::format, std::print, format specification, alignment, precision

**Goal:** write a whole line of output as one readable pattern. You need the widths and decimals from *Numbers as text*.

With a string stream, a table row becomes a chain of `setw`, `left` and `setprecision`, and you can no longer see what the row looks like. `std::format` puts the layout in one string and the values after it, like Python's `format`.

**Local experiment** · `<format>` is part of C++20 but arrived late in the libraries. You need GCC 13, Clang 17 or Visual Studio 2019 16.10. The board's oldest graders use GCC 11, so the labs can't use it. Save the program below as `table.cpp` and build it with `g++ -std=c++20 table.cpp -o table`.

### A placeholder

Each `{}` takes the next value. Instructions go after a colon:

```text
{:*>10.2f}
  │││ │ └── type: f means decimals
  │││ └──── precision: 2 decimals
  ││└────── width: 10 characters
  │└─────── alignment: < left, > right, ^ centre
  └──────── fill character: *
```

Every part is optional.

| Write | Result | Meaning |
|---|---|---|
| `std::format("{} of {}", 3, 8)` | `3 of 8` | Values in order |
| `std::format("{0}-{1}-{0}", 1, 2)` | `1-2-1` | Values by number |
| `std::format("{:.<8}", "api")` | `api.....` | Left, 8 wide, filled with dots. Text is left-aligned by default and numbers right. |
| `std::format("{:*>8.2f}", 3.14159)` | `****3.14` | Right, 8 wide, 2 decimals |
| `std::format("{:04}", 42)` | `0042` | Filled with zeros |
| `std::format("{:#x} {:b}", 255, 5)` | `0xff 101` | Hexadecimal with its prefix, binary |
| `std::format("{:.{}f}", 2.5, 3)` | `2.500` | The precision is a value too |
| `std::format("{{}}")` | `{}` | Doubled braces stand for themselves |

### Checked while compiling

`std::format("{:d}", "text")` doesn't compile, because `d` is for whole numbers. Neither does a pattern with more placeholders than values. The older C function `printf` accepts both and then reads the wrong memory, unless a warning stops you.

For this check, the pattern must be a constant. To use a pattern that is only known when the program runs, call `std::vformat`.

### Which one to use

| Tool | Good for | Limits |
|---|---|---|
| `std::to_string(n)` | A single whole number | No width or decimals |
| `std::ostringstream` with `<iomanip>` | Every compiler, including the graders | Long, and most settings stay switched on |
| `std::format` | New code | Needs a recent library |
| `std::println("{:>6} ms", t)` | Output to the screen | C++23 |

### The complete program

```cpp
#include <cassert>
#include <format>
#include <iostream>
#include <string>

std::string row(const std::string& name, int requests, double ms) {
    return std::format("{:<8}|{:>6}|{:>7.2f}", name, requests, ms);
}

int main() {
    assert(row("api", 1200, 3.14159) == "api     |  1200|   3.14");
    assert(std::format("{:*^9}", "mid") == "***mid***");
    assert(std::format("{0}-{1}-{0}", 1, 2) == "1-2-1");
    assert(std::format("{:04} {:#x} {:b}", 42, 255, 5) == "0042 0xff 101");
    assert(std::format("{:.{}f}", 2.5, 3) == "2.500");
    assert(std::format("{{}}") == "{}");

    std::cout << std::format("{:.<8}{:.>6}", "api", 1200) << '\n';
}
```

This program prints `api.......1200`. Without a fill character, the gaps are spaces, as in the first `assert`.

### Practice

1. In `row`, change `{:>6}` to `{:6}`. Nothing changes, because numbers are right-aligned by default. Then change `{:<8}` to `{:>8}`: the name moves to the right, and the first check fails. Undo both.
2. Add a fourth `{}` to the pattern in `row` without a value for it. The program doesn't compile.
3. Pass the name `"notifications"`. The row grows and the columns no longer line up, because a width never cuts a value. `{:<8.8}` limits text to 8 characters.

**Further reading:** [Format specification](https://en.cppreference.com/w/cpp/utility/format/spec)

## Chapter 4 review
id: cpp_strings_review
minutes: 5
summary: Searching, splitting, reading and formatting text on one page, and a routine for text tasks.
concepts: review, choosing a tool, splitting, formatting

**Goal:** turn a description of some text into a plan. The next lab combines this chapter with functions and validation.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Find a character or word | `s.find(x)` | Did you compare with `npos` before using the position? |
| Take a piece from `a` up to `b` | `s.substr(a, b - a)` | Is the second argument a length? |
| Remove spaces at the ends | `find_first_not_of`, `find_last_not_of` | What if there are only spaces? |
| Read words | `while (in >> word)` | |
| Read lines | `while (std::getline(in, line))` | Can a line be empty? |
| Split into fields | `find` in a loop | Do you keep empty fields, also at the end? |
| Join with a separator | Add it before every piece but the first | |
| Fixed width or decimals | `std::ostringstream` with `setw`, `fixed`, `setprecision` | Is `setw` repeated for each value? |

### A routine for text tasks

1. **Write down one ordinary line and its result.** Then add the odd ones: empty, only spaces, no separator, two separators, separator at the end.
2. **Cut from large to small:** text into lines, lines into fields, fields into values.
3. **Give each cut its own function.** `trim` and `split` are easy to check alone.
4. **Ask whether one pass is enough.** If the first line of the output depends on the last line of the input, read everything first and write afterwards.

## Tidy a settings file
id: tidy_settings
difficulty: medium
minutes: 20
summary: Clean up the lines of a settings file so that every equals sign is in the same column.
concepts: mixed practice

A team edits a settings file by hand, and everyone uses different spacing. Write `std::vector<std::string> solve(const std::string& text)`, which returns the lines of the file in a tidy form:

- Remove spaces and tabs at both ends of every line.
- A **setting** is a line that contains `=` and doesn't start with `#` once trimmed. The key is the part before its first `=` and the value is the part after it, both trimmed.
- Write each setting as the key, a space, `=`, a space and the value. Add spaces after shorter keys, so that every `=` in the file is in the same column.
- If the value is empty, the line ends with the `=`.
- All other lines, including empty ones, stay as they are after trimming.

For example, this text

```text
# cache
size=64
   timeout =  30

path=/a=b
```

gives these lines:

```text
# cache
size    = 64
timeout = 30

path    = /a=b
```

Lines are separated by `\n`. A `\n` at the end of the text doesn't start another line, and an empty text has no lines. A key is never empty, and all characters are ASCII.

### Hints
- When you reach `size=64`, do you already know in which column its `=` belongs?
- Two small functions do most of the work: one trims a string, one decides whether a trimmed line is a setting.
- Go through the lines twice. The first pass finds the longest key, and the second writes the settings.

### Starter
```cpp
#include <string>
#include <vector>

std::vector<std::string> solve(const std::string& text) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <sstream>
#include <string>
#include <vector>

std::string trim(const std::string& s) {
    std::size_t first = s.find_first_not_of(" \t");
    if (first == std::string::npos) return "";
    std::size_t last = s.find_last_not_of(" \t");
    return s.substr(first, last - first + 1);
}

// line is already trimmed.
bool is_setting(const std::string& line) {
    return line.find('=') != std::string::npos && line[0] != '#';
}

std::vector<std::string> solve(const std::string& text) {
    std::vector<std::string> lines;
    std::size_t width = 0;                       // length of the longest key
    std::istringstream in(text);
    std::string line;
    while (std::getline(in, line)) {
        line = trim(line);
        if (is_setting(line)) width = std::max(width, trim(line.substr(0, line.find('='))).size());
        lines.push_back(line);
    }
    for (std::string& out : lines) {
        if (!is_setting(out)) continue;
        std::size_t eq = out.find('=');
        std::string key = trim(out.substr(0, eq));
        std::string value = trim(out.substr(eq + 1));
        key.append(width - key.size(), ' ');
        out = key + " =";
        if (!value.empty()) out += " " + value;
    }
    return lines;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(text):
    lines = [line.strip(" \t") for line in text.split("\n")]
    if text == "" or text.endswith("\n"):
        lines.pop()
    pairs = [[part.strip(" \t") for part in line.split("=", 1)] if "=" in line and line[0] != "#" else None for line in lines]
    width = max([len(pair[0]) for pair in pairs if pair], default=0)
    return [(pair[0].ljust(width) + " = " + pair[1]).rstrip(" ") if pair else line for pair, line in zip(pairs, lines)]


CASES = [
    "# cache\nsize=64\n   timeout =  30\n\npath=/a=b\n",
    "",
    "\n",
    "a=1",
    "a=1\n",
    "a=1\n\n",
    "  \t \nname\t=\tAda Lovelace \t\n",
    "short=1\na much longer key = 2",
    "a much longer key = 2\nshort=1",
    "empty=\nother = x",
    "empty   =   ",
    "  # long comment = not a setting\nk=v",
    "#a=1",
    "just some words\nk = v",
    "[a much longer section name]\nk = v",
    "a==b\nbb = = c",
    "a = 1 # note = kept",
    "\n\n\nx=1",
]


def cases():
    rng = random.Random(4)
    out = [{"text": text} for text in CASES]
    gap = lambda: rng.choice(["", "", " ", "  ", "\t", " \t "])
    word = lambda: "".join(rng.choice("abcxyz_.") for _ in range(rng.randrange(1, 12)))
    for _ in range(25):
        lines = []
        for _ in range(rng.randrange(1, 9)):
            kind = rng.random()
            if kind < 0.65:
                body = word() + gap() + "=" + gap() + rng.choice(["", word(), word() + " " + word(), word() + "=" + word()])
            else:
                body = rng.choice(["", "# " + word(), "#" + word() + "=" + word(), word()])
            lines.append(gap() + body + gap())
        out.append({"text": "\n".join(lines) + rng.choice(["", "\n"])})
    return out


def build():
    return Problem(slug='tidy_settings', title='Tidy a settings file', difficulty='medium',
                   summary='mixed practice', params=['text'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        return gym::timed([&] { return solve(text); });
    });
}
```

### Editorial
The column of the first `=` depends on the longest key, which may be on the last line. One pass can't know it, so the solution reads all lines first and writes the settings in a second pass.

`trim` is used three times: for the line, the key and the value. `is_setting` is used in both passes. If each pass had its own version of the rule, one could count a comment's key and the other not, and the columns would be too wide.

Three details decide the odd cases:

- `find('=')` returns the first `=`, so the value of `path=/a=b` keeps the second one.
- `is_setting` looks for `=` first. An empty line has none, so `line[0]` is never read there.
- The space after `=` belongs to the value. Adding it only for a non-empty value avoids an invisible space at the end of the line.

`std::getline` already follows the rule about the final `\n`: it returns no extra line after it. `append(n, ' ')` adds the missing spaces. `std::left` with `std::setw(width)` in a string stream does the same.

# 5 · Arrays, pointers and memory
Addresses, pointer arithmetic, the stack and the heap: what the containers hide.

## Pointers
id: cpp_pointers
minutes: 8
summary: Store the address of an object, follow it, handle nullptr, and choose between a pointer and a reference.
concepts: pointers, address-of, dereference, nullptr, const pointers, arrow operator

**Goal:** read and write code that uses addresses. You need references from chapter 2.

You write a function that finds a user by name and lets the caller change that user. It can't return a copy, because the changes would be lost. It can't return a reference either, because sometimes there is no such user, and a reference must always refer to something. A **pointer** can do both: it says where an object is, or that there is none.

### An address in a variable

Every object is stored somewhere in memory, and that place has a number, its **address**. A pointer is a variable that holds an address.

<figure class="diagram">
<svg role="img" aria-label="The pointer p holds address 1000, where the int variable hits with value 7 is stored" viewBox="0 0 480 100" width="480" style="max-width:100%" text-anchor="middle">
<text x="130" y="18" class="d-muted">int* p = &amp;hits;</text><rect x="80" y="28" width="100" height="40" rx="4" class="d-c"/><text x="130" y="53" class="d-text">1000</text><text x="130" y="88" class="d-muted">p, an address</text>
<path class="d-line" d="M184 48L292 48" marker-end="url(#d-arrow)"/><text x="238" y="40" class="d-text">*p</text>
<text x="350" y="18" class="d-muted">address 1000</text><rect x="300" y="28" width="100" height="40" rx="4" class="d-a"/><text x="350" y="53" class="d-text">7</text><text x="350" y="88" class="d-muted">hits, an int</text>
</svg>
<figcaption><code>p</code> is the address. <code>*p</code> is the object at that address.</figcaption>
</figure>

| Write | Meaning | Common mistake |
|---|---|---|
| `int* p = &hits;` | `p` holds the address of `hits` | `int* a, b;` makes `b` a plain `int` |
| `*p` | The object `p` points to: read or write it | Using it when `p` points to nothing |
| `p = &misses;` | `p` now points to another object | Expecting `hits` to change |
| `int* p = nullptr;` | `p` points to nothing | Leaving out the value, so that `p` holds a random address |
| `if (p != nullptr)`, `if (p)` | Does it point to something? | |
| `u->name` | Member `name` of the object `u` points to, short for `(*u).name` | `u.name`, which doesn't compile |

The `&` has two jobs. In a type, `int& r` makes a reference. In front of a variable, `&hits` takes its address.

### Pointer or reference?

| | Reference `T&` | Pointer `T*` |
|---|---|---|
| Can be "nothing" | No | Yes, `nullptr` |
| Can refer to another object later | No | Yes |
| Use it for | Almost every parameter | An optional object, or a link that changes |

Following a null pointer is undefined behavior and usually ends the program. A function that takes or returns a pointer should say in a comment whether it can be null. Check before you follow one that can.

### What can change?

Read the declaration from right to left.

| Write | Can change `*p`? | Can change `p`? |
|---|---|---|
| `int* p` | Yes | Yes |
| `const int* p`: pointer to a constant `int` | No | Yes |
| `int* const p`: constant pointer to an `int` | Yes | No |

You will use the second form most often. Like `const T&`, it promises to read only.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

struct User {
    std::string name;
    int logins;
};

// The user with this name, or nullptr if there is none.
User* find_user(std::vector<User>& users, const std::string& name) {
    for (User& u : users) {
        if (u.name == name) return &u;
    }
    return nullptr;
}

int main() {
    int hits = 7, misses = 2;
    int* p = &hits;
    *p += 1;
    assert(hits == 8);
    p = &misses;                    // points elsewhere; hits stays 8
    assert(*p == 2 && hits == 8);

    const int* reader = &hits;      // reads hits, can't change it
    assert(*reader == 8);

    std::vector<User> users{{"ana", 3}, {"bo", 0}};
    User* ana = find_user(users, "ana");
    if (ana != nullptr) ana->logins += 1;
    assert(users[0].logins == 4);
    assert(find_user(users, "cy") == nullptr);

    std::cout << users[0].name << ' ' << users[0].logins << '\n';
}
```

This program prints `ana 4`.

### Practice

1. In `find_user`, change `User& u` to `User u`. The compiler warns that you return the address of a local variable: `u` is now a copy that disappears. Undo it.
2. Add `*reader = 1;`. The compiler refuses, because `reader` points to a constant. Undo it.
3. Write `const int* largest(const std::vector<int>& v)`, which returns the address of the largest element, or `nullptr` for an empty vector.

**Further reading:** [Pointer declaration](https://en.cppreference.com/w/cpp/language/pointer)

## Arrays and pointer arithmetic
id: cpp_arrays
minutes: 8
summary: Use arrays through a pointer and a length, walk a range with two pointers, and stay inside it.
concepts: arrays, std::array, decay, pointer arithmetic, half-open ranges, std::span

**Goal:** work on a block of values through its address. You need pointers from the previous lesson.

An audio driver hands your function a block of samples. The driver is written in C, so there is no vector, only the address of the first sample and a count. Graphics, network and operating system libraries work in the same way. A vector also stores its elements in one such block.

### One block, equal steps

An array holds elements of one type next to each other. Adding 1 to a pointer moves it to the next **element**, not to the next byte.

<figure class="diagram">
<svg role="img" aria-label="Four elements 3 1 4 1 with pointers data, data plus 1, and so on, and data plus 4 one past the end" viewBox="0 0 480 116" width="480" style="max-width:100%" text-anchor="middle">
<rect x="40" y="20" width="80" height="40" class="d-a"/><text x="80" y="45" class="d-text">3</text>
<rect x="120" y="20" width="80" height="40" class="d-a"/><text x="160" y="45" class="d-text">1</text>
<rect x="200" y="20" width="80" height="40" class="d-a"/><text x="240" y="45" class="d-text">4</text>
<rect x="280" y="20" width="80" height="40" class="d-a"/><text x="320" y="45" class="d-text">1</text>
<text x="80" y="80" class="d-text">data</text><text x="160" y="80" class="d-text">data + 1</text><text x="240" y="80" class="d-text">data + 2</text><text x="320" y="80" class="d-text">data + 3</text><text x="410" y="80" class="d-text d-bold">data + 4</text>
<text x="410" y="45" class="d-muted">no element</text><text x="410" y="102" class="d-muted">compare only</text>
</svg>
<figcaption>With 4 elements, <code>data + 4</code> is one past the last. You may compare with it, but not read it.</figcaption>
</figure>

| Write | Meaning |
|---|---|
| `int a[4] = {3, 1, 4, 1};` | Built-in array. The size is fixed while compiling. |
| `std::array<int, 4> a{3, 1, 4, 1};` | The same block, with `size()`, copying and comparison |
| `v.data()` | Address of the first element of a vector or `std::array` |
| `data[i]` | Element `i`, the same as `*(data + i)` |
| `last - first` | Number of elements between two pointers into one array |

When you pass a built-in array to a function, the function gets only a pointer to the first element. The size is lost, so pass it as well. In your own code, prefer `std::array` and `std::vector`, which know their size. C++20 has `std::span<const int>`, which carries the pointer and the length in one parameter.

### Two ways to describe a range

| Style | Parameters | Loop |
|---|---|---|
| Pointer and length | `const int* data, std::size_t n` | `for (std::size_t i = 0; i < n; ++i)` |
| First and last | `const int* first, const int* last` | `for (const int* p = first; p != last; ++p)` |

In the second style, `last` is one past the final element. This is a **half-open range**, written `[first, last)`. An empty range has `first == last`, and two neighbouring ranges share a boundary: `[a, m)` and `[m, b)` together are `[a, b)`. The standard library uses the same convention, so you will meet it again with iterators.

### Stay inside

Pointers don't know where their array ends. Reading or writing outside it is undefined behavior, and so is calculating an address further than one past the end. The sanitizers from chapter 3 catch most such accesses.

### The complete program

```cpp
#include <array>
#include <cassert>
#include <cstddef>
#include <iostream>
#include <vector>

long long sum(const int* data, std::size_t n) {
    long long total = 0;
    for (std::size_t i = 0; i < n; ++i) total += data[i];
    return total;
}

// First element equal to x in [first, last), or last if there is none.
const int* find(const int* first, const int* last, int x) {
    for (const int* p = first; p != last; ++p) {
        if (*p == x) return p;
    }
    return last;
}

int main() {
    int raw[4] = {3, 1, 4, 1};
    std::array<int, 4> fixed{3, 1, 4, 1};
    std::vector<int> grows{3, 1, 4, 1};
    assert(sum(raw, 4) == 9);
    assert(sum(fixed.data(), fixed.size()) == 9);
    assert(sum(grows.data(), grows.size()) == 9);
    assert(sum(raw + 1, 2) == 5);                 // the two middle elements

    const int* end = raw + 4;
    const int* four = find(raw, end, 4);
    assert(four - raw == 2);                      // its index
    assert(find(raw, end, 7) == end);             // not found
    assert(find(four + 1, end, 1) == raw + 3);    // go on after the match

    std::cout << *four << " at " << four - raw << '\n';
}
```

This program prints `4 at 2`.

### Practice

1. In `sum`, change `i < n` to `i <= n` and run with sanitizers. The report says `stack-buffer-overflow`, because `raw` is a local array. Undo it.
2. Write `void swap_values(int* a, int* b)`, which exchanges two values through their addresses.
3. Write `std::size_t count(const int* first, const int* last, int x)`. Check it with an empty range.

**Further reading:** [Array declaration](https://en.cppreference.com/w/cpp/language/array), [`std::array`](https://en.cppreference.com/w/cpp/container/array), [`std::span`](https://en.cppreference.com/w/cpp/container/span)

## Rotate a buffer in place
id: rotate_left
difficulty: medium
minutes: 15
concepts: pointers, pointer arithmetic, swapping, in-place algorithms

A log viewer keeps the last lines in a fixed buffer and rotates it to display them in order. Write `void solve(int* data, std::size_t n, std::size_t k)` that rotates the `n` values at `data` left by `k` positions **in place**: the element at index `k % n` moves to index 0. Use O(1) extra memory: no second array, no `std::vector` and no `std::rotate`.

`{1, 2, 3, 4, 5}` rotated by 2 becomes `{3, 4, 5, 1, 2}`. `k` can exceed `n`, and `n` can be 0.

### Hints
- Reverse the first `k`, reverse the rest, then reverse everything.
- Write a helper `void reverse(int* first, int* last)` for the half-open range `[first, last)`: decrement `last`, swap `*first` and `*last`, increment `first`, until the pointers meet.

### Starter
```cpp
#include <cstddef>

void solve(int* data, std::size_t n, std::size_t k) {
}
```

### Solution
```cpp
#include <cstddef>

void reverse(int* first, int* last) {      // reverses [first, last)
    while (first < last) {
        --last;
        if (first == last) break;
        int tmp = *first;
        *first = *last;
        *last = tmp;
        ++first;
    }
}

void solve(int* data, std::size_t n, std::size_t k) {
    if (n == 0) return;
    k %= n;
    reverse(data, data + k);
    reverse(data + k, data + n);
    reverse(data, data + n);
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(data, k):
    if not data:
        return []
    k %= len(data)
    return data[k:] + data[:k]


def big(n=2_000_000, k=777_777):
    rng = random.Random(5)
    return {"data": [rng.randrange(1000) for _ in range(n)], "k": k}


def extra():
    rng = random.Random(11)
    return [{"data": list(range(n)), "k": rng.randrange(0, 3 * n + 1)} for n in [1, 2, 3, 7, 10, 31]] + [
        {**big(300_000, 111_111), "_name": "300 000 values"}]

CASES = [
        [[1, 2, 3, 4, 5], 2],
        [[1, 2, 3, 4, 5], 0],
        [[1, 2, 3, 4, 5], 5],
        [[1, 2, 3, 4, 5], 7],
        [[], 3],
        [[9], 100],
        [[1, 2], 1],
        [[1, 2, 3, 4, 5, 6], 3],
]


def cases():
    return [dict(zip(['data', 'k'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='rotate_left', title='Rotate a buffer in place', difficulty='medium',
                   summary='pointers, pointer arithmetic, swapping, in-place algorithms', params=['data', 'k'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto data = gym::as<std::vector<int>>(args[0]);
        auto k = gym::as<long long>(args[1]);
        return gym::timed([&] {
            solve(data.data(), data.size(), static_cast<std::size_t>(k));
            return data;
        });
    });
}
```

### Editorial
Rotating left by `k` is the same as swapping two blocks, A B → B A, and three reversals do it: reverse A, reverse B, reverse the whole thing (Aᴿ Bᴿ)ᴿ = B A. Each element moves twice, so it is O(n) time and O(1) memory. Two pointer pitfalls: `k` must be reduced modulo `n` first (otherwise `data + k` is past the end, undefined even if you never read it), and `n == 0` must return before `k %= n` divides by zero. This is how `std::rotate` works for bidirectional iterators; in real code, call `std::rotate(data, data + k % n, data + n)`.

## Grids in one block: row strides
id: cpp_strides
minutes: 8
summary: Store a 2D grid in one array, address any cell with a stride, and copy a rectangle with pointers.
concepts: row-major layout, stride, pointer arithmetic, padding, overlap

**Goal:** work on a rectangle inside a larger grid without copying it. You need arrays and pointer arithmetic from this chapter.

An image has 1920 × 1080 pixels, and you want to blur only a face in it. Memory has no rows and columns, only one long line of cells. You need a rule that turns a row and a column into a position, also for a rectangle in the middle.

### Rows one after another

Store row 0, then row 1, and so on. This order is called **row-major**. In a grid with `cols` columns, cell `(r, c)` is at index `r * cols + c`: skip `r` full rows, then `c` cells.

<figure class="diagram">
<svg role="img" aria-label="A grid with 4 rows and 6 columns. The 2 by 3 tile that starts at row 1, column 2 covers cells 12 to 14 and 22 to 24. One row down is 6 elements further." viewBox="0 0 480 170" width="480" style="max-width:100%" text-anchor="middle">
<rect x="40" y="20" width="48" height="32" class="d-a"/><text x="64" y="41" class="d-text">0</text>
<rect x="88" y="20" width="48" height="32" class="d-a"/><text x="112" y="41" class="d-text">1</text>
<rect x="136" y="20" width="48" height="32" class="d-a"/><text x="160" y="41" class="d-text">2</text>
<rect x="184" y="20" width="48" height="32" class="d-a"/><text x="208" y="41" class="d-text">3</text>
<rect x="232" y="20" width="48" height="32" class="d-a"/><text x="256" y="41" class="d-text">4</text>
<rect x="280" y="20" width="48" height="32" class="d-a"/><text x="304" y="41" class="d-text">5</text>
<rect x="40" y="52" width="48" height="32" class="d-a"/><text x="64" y="73" class="d-text">10</text>
<rect x="88" y="52" width="48" height="32" class="d-a"/><text x="112" y="73" class="d-text">11</text>
<rect x="136" y="52" width="48" height="32" class="d-c"/><text x="160" y="73" class="d-text">12</text>
<rect x="184" y="52" width="48" height="32" class="d-c"/><text x="208" y="73" class="d-text">13</text>
<rect x="232" y="52" width="48" height="32" class="d-c"/><text x="256" y="73" class="d-text">14</text>
<rect x="280" y="52" width="48" height="32" class="d-a"/><text x="304" y="73" class="d-text">15</text>
<rect x="40" y="84" width="48" height="32" class="d-a"/><text x="64" y="105" class="d-text">20</text>
<rect x="88" y="84" width="48" height="32" class="d-a"/><text x="112" y="105" class="d-text">21</text>
<rect x="136" y="84" width="48" height="32" class="d-c"/><text x="160" y="105" class="d-text">22</text>
<rect x="184" y="84" width="48" height="32" class="d-c"/><text x="208" y="105" class="d-text">23</text>
<rect x="232" y="84" width="48" height="32" class="d-c"/><text x="256" y="105" class="d-text">24</text>
<rect x="280" y="84" width="48" height="32" class="d-a"/><text x="304" y="105" class="d-text">25</text>
<rect x="40" y="116" width="48" height="32" class="d-a"/><text x="64" y="137" class="d-text">30</text>
<rect x="88" y="116" width="48" height="32" class="d-a"/><text x="112" y="137" class="d-text">31</text>
<rect x="136" y="116" width="48" height="32" class="d-a"/><text x="160" y="137" class="d-text">32</text>
<rect x="184" y="116" width="48" height="32" class="d-a"/><text x="208" y="137" class="d-text">33</text>
<rect x="232" y="116" width="48" height="32" class="d-a"/><text x="256" y="137" class="d-text">34</text>
<rect x="280" y="116" width="48" height="32" class="d-a"/><text x="304" y="137" class="d-text">35</text>
<text x="410" y="80" class="d-text">tile[0] is 12</text><text x="410" y="112" class="d-text">tile[6] is 22</text><text x="410" y="140" class="d-muted">stride = 6</text>
</svg>
<figcaption>The tile is 3 cells wide, but one row down is 6 elements further, the width of the grid.</figcaption>
</figure>

One block has two advantages over a `std::vector<std::vector<int>>`. There is one allocation instead of one for each row, and neighbouring cells are next to each other in memory, which processors read much faster.

### A rectangle is a pointer and three numbers

A **tile** needs no memory of its own. Four values describe it:

| Value | For the tile above | Meaning |
|---|---|---|
| `tile` | `grid.data() + 1 * 6 + 2` | Address of its first cell |
| `rows`, `cols` | 2, 3 | Its size |
| `stride` | 6 | Elements from one row to the next |

Cell `(r, c)` of the tile is `tile[r * stride + c]`. The stride belongs to the grid, not to the tile. The most common mistake is to multiply by the tile's own width.

Image and matrix libraries take the same parameter, often called `pitch` or `leading dimension`. It can be larger than the visible width, because libraries add unused cells at the end of each row to place rows at favourable addresses.

### Copying within one grid

If the source and the destination overlap, a loop can overwrite cells that it still has to read. Move `1 2 3` one place to the right, from left to right:

| Step | Cells |
|---|---|
| Before | `1 2 3 _` |
| Copy cell 0 to 1 | `1 1 3 _`: the 2 is lost |
| Copy cell 1 to 2 | `1 1 1 _` |

From right to left, every cell is read before it is overwritten, and the result is `1 1 2 3`. For a move to the left, it is the other way round.

| The destination starts | Copy |
|---|---|
| Later in memory than the source | From the last cell to the first |
| Earlier | From the first cell to the last |

### The complete program

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <vector>

long long sum_tile(const int* tile, std::size_t stride, std::size_t rows, std::size_t cols) {
    long long total = 0;
    for (std::size_t r = 0; r < rows; ++r) {
        const int* row = tile + r * stride;       // start of row r of the tile
        for (std::size_t c = 0; c < cols; ++c) total += row[c];
    }
    return total;
}

int main() {
    const std::size_t rows = 4, cols = 6;
    std::vector<int> grid(rows * cols);
    for (std::size_t r = 0; r < rows; ++r) {
        for (std::size_t c = 0; c < cols; ++c) grid[r * cols + c] = static_cast<int>(10 * r + c);
    }

    const int* tile = grid.data() + 1 * cols + 2;   // row 1, column 2
    assert(tile[0] == 12);
    assert(tile[cols] == 22);                       // one row down
    std::cout << sum_tile(tile, cols, 2, 3) << '\n';
}
```

This program prints `108`, the sum of 12, 13, 14, 22, 23 and 24.

### Practice

1. Pass 3 instead of `cols` as the stride. The result is 95, because the second "row" is now 15, 20 and 21. Nothing warns you. Undo it.
2. Call `sum_tile` for the last column only: which address, and which size? The result is 80.
3. Write `void fill_tile(int* tile, std::size_t stride, std::size_t rows, std::size_t cols, int value)`. Check that the cells around the tile don't change.

**Further reading:** [Row-major order](https://en.wikipedia.org/wiki/Row-_and_column-major_order)

## Copy a tile between grids
id: copy_tile
difficulty: medium
minutes: 18
concepts: pointers, stride, row-major layout, overlap

A window manager moves rectangles of pixels around, often within the same frame buffer. Write

`void solve(const int* src, std::size_t src_stride, int* dst, std::size_t dst_stride, std::size_t rows, std::size_t cols)`

which copies the `rows` × `cols` tile whose first cell is `*src` to the tile whose first cell is `*dst`. Rows of the source are `src_stride` elements apart, rows of the destination `dst_stride`.

- Write only the cells of the destination tile. Everything around it stays as it was.
- The tiles may overlap when they are in the same grid (then the strides are equal). The destination must end up with the values the source had **before** the call.
- `rows` or `cols` can be 0. Allocate nothing.

Moving the 1 × 3 tile at column 0 of the grid `{1, 2, 3, 4}` to column 1 gives `{1, 1, 2, 3}`.

### Hints
- Row `r` of the source starts at `src + r * src_stride`.
- If `dst` is after `src` in memory, go through the rows from last to first, and through each row from right to left.
- Count down with an unsigned index as `for (std::size_t r = rows; r-- > 0;)`.

### Starter
```cpp
#include <cstddef>

void solve(const int* src, std::size_t src_stride, int* dst, std::size_t dst_stride,
           std::size_t rows, std::size_t cols) {
}
```

### Solution
```cpp
#include <cstddef>
#include <functional>

void solve(const int* src, std::size_t src_stride, int* dst, std::size_t dst_stride,
           std::size_t rows, std::size_t cols) {
    if (std::less<const int*>{}(src, dst)) {       // destination later in memory: copy backwards
        for (std::size_t r = rows; r-- > 0;)
            for (std::size_t c = cols; c-- > 0;) dst[r * dst_stride + c] = src[r * src_stride + c];
    } else {
        for (std::size_t r = 0; r < rows; ++r)
            for (std::size_t c = 0; c < cols; ++c) dst[r * dst_stride + c] = src[r * src_stride + c];
    }
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

PARAMS = ["grid", "width", "other", "other_width", "src_at", "dst_at", "size"]


def reference(grid, width, other, other_width, src_at, dst_at, size):
    out = list(other) if other_width else list(grid)
    out_width = other_width or width
    (sr, sc), (dr, dc), (rows, cols) = src_at, dst_at, size
    for r in range(rows):
        for c in range(cols):
            out[(dr + r) * out_width + dc + c] = grid[(sr + r) * width + sc + c]
    return out


def numbers(n, start=1):
    return list(range(start, start + n))


def within(width, height, src_at, dst_at, size):
    return [numbers(width * height), width, [], 0, src_at, dst_at, size]


CASES = [
    within(4, 1, [0, 0], [0, 1], [1, 3]),
    [numbers(12), 4, [0] * 15, 5, [0, 1], [1, 2], [2, 3]],
    within(6, 5, [0, 0], [1, 1], [4, 5]),
    within(6, 5, [1, 1], [0, 0], [4, 5]),
    within(6, 5, [0, 1], [1, 0], [3, 4]),
    within(6, 5, [1, 0], [0, 1], [3, 4]),
    within(6, 5, [2, 2], [2, 2], [2, 3]),
    within(3, 3, [0, 0], [1, 1], [0, 2]),
    within(3, 3, [0, 0], [1, 1], [2, 0]),
    [[7], 1, [0, 0, 0, 0], 2, [0, 0], [1, 1], [1, 1]],
]


def cases():
    rng = random.Random(4)
    out = [dict(zip(PARAMS, c)) for c in CASES]
    for _ in range(12):
        w, h = rng.randint(3, 9), rng.randint(3, 9)
        rows, cols = rng.randint(1, h), rng.randint(1, w)
        spot = lambda: [rng.randint(0, h - rows), rng.randint(0, w - cols)]
        out.append(dict(zip(PARAMS, within(w, h, spot(), spot(), [rows, cols]))))
    return out


def big(seed=0):
    return dict(zip(PARAMS, within(1000, 1000, [0, 0], [1, 1], [999, 999])))


def build():
    return Problem(slug="copy_tile", title="Copy a tile between grids", difficulty="medium",
                   summary="pointers, stride, row-major layout, overlap", params=PARAMS,
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto grid = gym::as<std::vector<int>>(args[0]);
        auto width = gym::as<std::size_t>(args[1]);
        auto other = gym::as<std::vector<int>>(args[2]);
        auto other_width = gym::as<std::size_t>(args[3]);
        auto src = gym::as<std::pair<std::size_t, std::size_t>>(args[4]);
        auto dst = gym::as<std::pair<std::size_t, std::size_t>>(args[5]);
        auto size = gym::as<std::pair<std::size_t, std::size_t>>(args[6]);
        std::vector<int>& to = other_width ? other : grid;
        std::size_t to_width = other_width ? other_width : width;
        return gym::timed([&] {
            solve(grid.data() + src.first * width + src.second, width,
                  to.data() + dst.first * to_width + dst.second, to_width, size.first, size.second);
            return to;
        });
    });
}
```

### Editorial
The copy is a double loop over `r * stride + c`; the overlap is the exercise. Copying forward when the destination starts later in memory reads cells the loop has already overwritten, so a tile moved one column right fills with its first value. Going backwards fixes that and would break the opposite move. Comparing the start pointers is enough to choose: with equal strides, cells of both tiles come in the same order in memory, so if the destination is later, each write lands on a source cell that a backward loop has already read.

`std::less` is used because `<` on pointers into unrelated arrays is unspecified, while `std::less` always gives a consistent order. In production you would copy each row with `std::memmove` or `std::copy` / `std::copy_backward`, and still choose the order of the **rows** yourself.

## Stack, heap and lifetime
id: cpp_lifetime
minutes: 9
summary: Know how long each object lives, and recognize leaks and dangling pointers.
concepts: stack, heap, lifetime, new, delete, dangling pointers, memory leaks

**Goal:** tell whether the object behind a pointer still exists. You need pointers and vectors.

Your program keeps a pointer to the first element of a vector. Later it adds one element, and the pointer now leads to memory that belongs to something else. The program works in every test and fails once a week in production. A pointer stores only an address. It can't tell you that the object has gone.

### How long does an object live?

| Kind | Example | Lives until |
|---|---|---|
| Local variable, on the **stack** | `int n = 3;` | The end of its block `{ }` |
| Elements of a container | `std::vector<int> v{1, 2};` | The container removes or moves them, or ends itself |
| Object on the **heap** | `int* p = new int(3);` | You call `delete p;` |
| Global or `static` variable | `static int calls = 0;` | The end of the program |

The stack is a small area, often 8 MB or less, where local variables come and go with each function call. The heap is the rest of the memory. Use it for data that is large, or whose size is known only when the program runs, or that must outlive the function. A vector is a small object whose elements are on the heap. It frees them at the end of its own life.

### Three ways to go wrong

| Mistake | How it happens | What you see |
|---|---|---|
| **Dangling pointer**: the object is gone | Returning `&local`; keeping a pointer into a vector that grows; using `p` after `delete p` | Wrong values or a crash, often much later |
| **Leak**: nobody frees the object | Losing the last pointer to it; returning early before `delete` | Memory use that grows until the program dies |
| **Double free**: it is freed twice | Two pointers to one object, and both delete it | A crash inside the memory library |

A vector moves its elements to a larger block when it runs out of space. All pointers and references to its elements are then invalid, and so are the variables of a range-for over it. Store an **index** instead of a pointer if the vector may grow.

### `new` and `delete`

| Create | Free |
|---|---|
| `int* p = new int(3);` | `delete p;` |
| `int* a = new int[100];` | `delete[] a;` |

The two forms can't be mixed. You will see them in older code and inside containers. In your own programs, you almost never need them:

| You need | Use |
|---|---|
| Many values | `std::vector` |
| Text | `std::string` |
| One object on the heap | `std::unique_ptr`, in chapter 11 |

These free their memory by themselves, also when a function returns early.

### The complete program

`Buffer` owns a block for as long as it lives. The code after `~` runs when the object is destroyed. Chapter 6 explains it in detail.

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <vector>

struct Buffer {
    int* data;
    Buffer(std::size_t n) : data(new int[n]{}) {}
    ~Buffer() { delete[] data; }                  // runs by itself at the end of the block
    Buffer(const Buffer&) = delete;               // no copies: two owners would free it twice
    Buffer& operator=(const Buffer&) = delete;
};

int main() {
    int* p = new int(3);
    *p += 1;
    assert(*p == 4);
    delete p;
    p = nullptr;                                  // can't be used by accident any more

    {
        Buffer b(100);
        b.data[99] = 7;
        assert(b.data[0] == 0);
    }                                             // freed here

    std::vector<int> v{10, 20, 30};
    std::size_t second = 1;                       // an index stays valid when v grows
    for (int i = 0; i < 1000; ++i) v.push_back(i);
    assert(v[second] == 20);

    std::cout << v[second] << ' ' << v.size() << '\n';
}
```

This program prints `20 1003`.

### Practice

1. Remove `delete p;` and run with sanitizers on Linux. At the end, the program reports a leak of 4 bytes. Undo it.
2. Before the loop, add `int* q = &v[1];` and after it `std::cout << *q;`. The sanitizer reports `heap-use-after-free` and shows where the memory was freed: in `push_back`. Undo it.
3. Remove the two `= delete` lines from `Buffer` and add `Buffer c = b;` inside the block. The report says `attempting double-free`. Undo it.

**Further reading:** [Storage duration](https://en.cppreference.com/w/cpp/language/storage_duration), [Avoid calling new and delete explicitly](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rr-newdelete)

## Read a sanitizer report
id: cpp_sanitizers
minutes: 7
summary: What AddressSanitizer prints for memory errors, which line to read first, and how to get from the report to the bug.
concepts: AddressSanitizer, UBSan, heap-buffer-overflow, debugging, undefined behavior

**Goal:** get from a memory error report to the wrong assumption in the code. You need the kinds of memory errors from the previous lesson.

Chapter 3 showed how to find the line where a bad access happens. For memory errors, that line is often innocent. A function that writes one step too far did what it was told: the caller gave it a block that is too small. The rest of the report helps you find out who is wrong.

### An example

`open_gap` moves elements to the right to make room for a new one.

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>

// Shifts data[at..n) one place right to make room. data must have space for capacity values.
void open_gap(int* data, std::size_t n, std::size_t capacity, std::size_t at) {
    assert(at <= n && n < capacity);
    for (std::size_t i = n; i > at; --i) data[i] = data[i - 1];
}

int main() {
    int* data = new int[4]{10, 20, 40};
    open_gap(data, 3, 4, 2);
    data[2] = 30;
    for (int i = 0; i < 4; ++i) std::cout << data[i] << (i < 3 ? "," : "\n");
    delete[] data;
}
```

This program prints `10,20,30,40`. Now change `new int[4]` to `new int[3]`. The caller still claims a capacity of 4, so the `assert` doesn't help. Without sanitizers the program usually prints the right answer, which is why such bugs reach production. With them, it stops:

```text
ERROR: AddressSanitizer: heap-buffer-overflow on address 0x50200000001c ...
WRITE of size 4 at 0x50200000001c thread T0
    #0 in open_gap(int*, unsigned long, unsigned long, unsigned long) gap.cpp:8
    #1 in main gap.cpp:13
0x50200000001c is located 0 bytes after 12-byte region ...
allocated by thread T0 here:
    #1 in main gap.cpp:12
```

### Read it in this order

1. **The kind of error,** in the first line.
2. **The access:** `READ` or `WRITE`, and the first line that names your file. Here it is the write in line 8.
3. **The region:** how large the block is, and where the access was. "0 bytes after a 12-byte region" means the element right after the end: 12 bytes are three `int` values, and the code touched a fourth.
4. **The history:** where the block was allocated, and for a dangling pointer also where it was freed.

| Kind | Meaning | Look first at |
|---|---|---|
| `heap-buffer-overflow` | Outside a heap block, such as a vector's elements | The size at the allocation, and the loop limit |
| `stack-buffer-overflow` | Outside a local array | The loop limit |
| `heap-use-after-free` | The block was already freed | `freed by thread`: who freed or moved it? |
| `attempting double-free` | Freed twice | Which two objects own it? |
| `detected memory leaks` | Never freed | `allocated from`: who should own it? |

The labs in this course run with these checks, and a failed submission shows you the report.

### Fix the assumption

The report shows where the damage happens. Ask which assumption was false there, and who should have made sure of it. In the example, `open_gap` assumes room for one more value. The mistake is in line 12, not in line 8.

Skipping the write with an extra `if` would silence the report and lose a value without a word. A fix that only removes the report is not a fix.

### Practice

1. Make the change to `new int[3]`, build with `-g -fsanitize=address,undefined` and find all four parts in the report.
2. Pass the true capacity, 3, as well. The `assert` now stops the program before the bad write, with a message that names the broken rule. Undo both changes.
3. After `delete[] data;`, add `std::cout << data[0];`. Compare the lines `freed by` and `allocated by` with your code.

**Further reading:** [AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html)

## Fix the bug: keep the lowest latencies
id: fix_sorted_insert
difficulty: medium
minutes: 12
concepts: debugging, out-of-bounds writes, AddressSanitizer, edge cases

A dashboard keeps the `cap` lowest latencies seen so far in a fixed array, sorted ascending. `insert_sorted(data, n, cap, x)` is called for every new value `x`. `data` has room for exactly `cap` values, of which the first `n` are in use. It returns the new count.

- While `n < cap`, `x` is inserted in its place and the count grows by one.
- When the array is full, `x` replaces the largest value if it is smaller than it, and is dropped otherwise. The count stays `cap`.
- `cap` can be 0.

The code below is in production. It gives the right numbers in every demo and occasionally crashes the service somewhere else. Submit it once to see the sanitizer's report, then fix it.

### Hints
- The report says `heap-buffer-overflow`, `WRITE of size 4`. What is `i` on the first turn of the loop when `n == cap`?
- When the array is full, decide first whether `x` belongs in it at all. If it does, the last value is the one to lose.

### Starter
```cpp
#include <cstddef>

std::size_t insert_sorted(int* data, std::size_t n, std::size_t cap, int x) {
    std::size_t i = n;
    while (i > 0 && data[i - 1] > x) {
        data[i] = data[i - 1];
        --i;
    }
    data[i] = x;
    return n < cap ? n + 1 : cap;
}
```

### Solution
```cpp
#include <cstddef>

std::size_t insert_sorted(int* data, std::size_t n, std::size_t cap, int x) {
    if (n == cap) {
        if (cap == 0 || data[cap - 1] <= x) return cap;
        --n;                                   // the largest value makes room
    }
    std::size_t i = n;
    while (i > 0 && data[i - 1] > x) {
        data[i] = data[i - 1];
        --i;
    }
    data[i] = x;
    return n + 1;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(cap, values):
    return sorted(values)[:cap]


def cases():
    rng = random.Random(6)
    fixed = [
        [3, [30, 10, 20]],
        [3, [30, 10, 20, 15]],
        [3, [30, 10, 20, 40]],
        [2, [5, 5, 5, 5]],
        [1, [9, 8, 10, 7]],
        [0, [1, 2]],
        [4, []],
    ]
    return [{"cap": c, "values": v} for c, v in fixed] + [
        {"cap": c, "values": [rng.randrange(-1000, 1000) for _ in range(500)]} for c in (7, 64, 500, 600)]


def build():
    return Problem(slug="fix_sorted_insert", title="Fix the bug: keep the lowest latencies", difficulty="medium",
                   summary="debugging, out-of-bounds writes, AddressSanitizer, edge cases",
                   params=["cap", "values"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <memory>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto cap = gym::as<std::size_t>(args[0]);
        auto values = gym::as<std::vector<int>>(args[1]);
        return gym::timed([&] {
            std::unique_ptr<int[]> data(new int[cap]);      // exactly cap: a write past it is reported
            std::size_t n = 0;
            for (int x : values) n = insert_sorted(data.get(), n, cap, x);
            return std::vector<int>(data.get(), data.get() + std::min(n, cap));
        });
    });
}
```

### Editorial
The loop assumes there is a free slot at `data[n]`. That holds until the array fills up, and from then on every accepted value writes `data[cap]`, one `int` past the allocation. The answer still looks right because the count is clamped to `cap`; what breaks is whatever the allocator put next to the array.

The fix is to establish the assumption rather than patch the write. When the array is full, either `x` is not among the lowest and nothing happens, or the largest value leaves and `n` really is smaller than `cap`. Wrapping the write in `if (i < cap)` would also silence the report, but the loop would still read and shift one element too many. `cap == 0` needs its own check: `data[cap - 1]` would index with a huge unsigned number.

## Chapter 5 review
id: cpp_memory_review
minutes: 5
summary: Pointers, ranges and lifetime on one page, and a check list for code that works in place.
concepts: review, half-open ranges, in-place algorithms, lifetime

**Goal:** plan code that works directly on memory. The next lab combines pointers with the all-or-nothing rule from chapter 2.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Refer to an object that may be missing | `T*`, with `nullptr` for "none" | Do you check it before `*` or `->`? |
| Read a block from another library | `const T* data, std::size_t n` | Is `n` the number of elements, not bytes? |
| Describe a part of an array | Half-open range `[first, last)` | Does the empty range work? |
| Address a cell of a grid | `r * stride + c` | Is the stride the width of the grid? |
| Remember an element of a growing vector | Its index | |
| Own many values | `std::vector` | |

### Before you write in place

1. **How much room is there?** Compare the number of used elements with the capacity before the first write.
2. **What does each write destroy?** Work in the direction in which every value is read before it is overwritten.
3. **What happens with 0 elements?** Subtracting from an unsigned 0 wraps around, so test before you subtract.
4. **Does it work for the first and the last element?** Most errors in such code are one step too far or one step short.

Draw a row of four or five boxes and go through the loop by hand. It takes a minute and finds most of these mistakes.

## Merge late samples into a buffer
id: merge_late
difficulty: medium
minutes: 20
summary: Add sorted samples to a sorted buffer without a second array, or leave it unchanged if there is no room.
concepts: mixed practice

A sensor hub keeps timestamps in a fixed buffer, sorted in ascending order. After a network failure, a sorted batch of late timestamps arrives. The hub has no memory to spare for a copy.

Write `std::size_t solve(int* data, std::size_t n, std::size_t cap, const int* late, std::size_t m)`:

- `data` has room for exactly `cap` values, and the first `n` are in use. `n` is never larger than `cap`.
- `late` holds `m` values. It doesn't overlap with `data`.
- If all values fit, put them in `data`, so that its first `n + m` values are sorted, and return `n + m`.
- If they don't all fit, change nothing and return `n`.

Equal timestamps are all kept. Don't use a second array or a container. If `m` is 0, `late` may be `nullptr`.

| `data` in use | `cap` | `late` | Returns | `data` in use after |
|---|---|---|---|---|
| `1 4 9` | 6 | `2 4` | 5 | `1 2 4 4 9` |
| `1 4 9` | 4 | `2 4` | 3 | `1 4 9` |
| nothing | 2 | `5 6` | 2 | `5 6` |

### Hints
- If you start with the smallest values, where do you put the 4 that is in the way of the 2?
- The free room is at the end of the buffer. Which value belongs in the last place of the result?
- Keep three positions: the last unread value of `data`, the last unread value of `late`, and the place to write next. When `late` is used up, everything else is already in place.

### Starter
```cpp
#include <cstddef>

std::size_t solve(int* data, std::size_t n, std::size_t cap, const int* late, std::size_t m) {
    return n;
}
```

### Solution
```cpp
#include <cstddef>

std::size_t solve(int* data, std::size_t n, std::size_t cap, const int* late, std::size_t m) {
    if (m > cap - n) return n;
    std::size_t i = n;              // unread values in data
    std::size_t j = m;              // unread values in late
    while (j > 0) {
        std::size_t to = i + j - 1;
        if (i > 0 && data[i - 1] > late[j - 1]) {
            data[to] = data[i - 1];
            --i;
        } else {
            data[to] = late[j - 1];
            --j;
        }
    }
    return n + m;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

BIG = 2**31 - 1


def reference(data, cap, late):
    merged = sorted(data + late) if len(data) + len(late) <= cap else data
    return [len(merged), merged]


CASES = [
    [[1, 4, 9], 6, [2, 4]],
    [[1, 4, 9], 4, [2, 4]],
    [[], 2, [5, 6]],
    [[], 0, []],
    [[], 0, [1]],
    [[3], 1, []],
    [[3], 1, [1]],
    [[5, 6, 7], 6, [1, 2, 3]],
    [[1, 2, 3], 6, [5, 6, 7]],
    [[1, 2, 3], 5, [5, 6, 7]],
    [[2, 2], 4, [2, 2]],
    [[-BIG - 1, BIG], 4, [-BIG - 1, BIG]],
    [[10], 9, [1, 2, 3, 11]],
]


def cases():
    rng = random.Random(8)
    out = [{"data": data, "cap": cap, "late": late} for data, cap, late in CASES]
    for _ in range(25):
        data = sorted(rng.randrange(0, 60) for _ in range(rng.randrange(0, 20)))
        late = sorted(rng.randrange(0, 60) for _ in range(rng.randrange(0, 20)))
        cap = max(len(data), len(data) + len(late) + rng.choice([-1, 0, 0, 0, 5]))
        out.append({"data": data, "cap": cap, "late": late})
    return out


def build():
    return Problem(slug='merge_late', title='Merge late samples into a buffer', difficulty='medium',
                   summary='mixed practice', params=['data', 'cap', 'late'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <memory>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto data = gym::as<std::vector<int>>(args[0]);
        auto cap = gym::as<std::size_t>(args[1]);
        auto late = gym::as<std::vector<int>>(args[2]);
        std::unique_ptr<int[]> buffer(new int[cap]);      // exactly cap: a write past it is reported
        std::copy(data.begin(), data.end(), buffer.get());
        return gym::timed([&] {
            std::size_t used = solve(buffer.get(), data.size(), cap, late.empty() ? nullptr : late.data(), late.size());
            return std::make_pair(used, std::vector<int>(buffer.get(), buffer.get() + std::min(used, cap)));
        });
    });
}
```

### Editorial
The free room is at the end, so fill the result from the end. The largest value of all is the last one of `data` or the last one of `late`. Write it to position `n + m - 1`, step back in the array it came from, and repeat. This is the same idea as copying an overlapping tile backwards: no value is overwritten before it has been read.

That is always safe, because the place to write is `i + j - 1`. While `late` still has values, `j` is at least 1, so this position is never before `data[i - 1]`, the last unread value.

The loop ends when `late` is used up. The remaining values of `data` are already where they belong. In the opposite case, when `data` runs out first, the loop goes on and copies the rest of `late`; the test `i > 0` protects `data[i - 1]`.

The check comes before any write, which gives the all-or-nothing result. It is written `m > cap - n` because `n` is never larger than `cap`, so the subtraction can't wrap around.

Every value moves at most once. Inserting the late values one by one also works, but it shifts the end of the buffer again for each of them.

# 6 · Classes and operators
Your own types: constructors, invariants, const members, operators and comparisons.

## Structs and classes
id: cpp_classes
minutes: 9
summary: Group data in a struct, and protect a rule about it with a class, private members and const functions.
concepts: struct, class, member functions, private, invariants, const member functions

**Goal:** design a type that can't get into a wrong state. You need functions and references.

A shop stores a customer's balance in an `int`. Forty places in the program change it. One of them forgets to check, and a balance becomes negative. To find it, you have to read all forty. If the balance belongs to a **class**, only the functions of that class can change it, and there is one place to check.

### Group data with a struct

You have used `struct` to group values. Its **members** can have default values and functions.

```cpp
struct Point {
    double x = 0;
    double y = 0;
};
Point p{3, 4};   // in the order of the members
Point origin;    // uses the defaults
```

### Protect a rule with a class

A rule that must always be true for an object is an **invariant**, such as "the balance is never negative".

| Part | Meaning |
|---|---|
| `class Account { ... };` | A new type. The `;` at the end is required. |
| `public:` | Everyone can use what follows |
| `private:` | Only functions of this class can use what follows |
| `bool withdraw(int cents)` | A **member function**. Call it with `a.withdraw(300)`. |
| `cents_` | A member. The final `_` is a common way to mark private members. |

Inside a member function, `cents_` means the member of the object that the function was called on.

`struct` and `class` differ in one point only: without a label, members of a `struct` are public and members of a `class` are private.

| Use | When |
|---|---|
| `struct` | Any combination of values is fine, such as a point |
| `class` with private members | The values depend on each other, or some values are wrong |

Every public function may assume that the invariant holds when it starts, and must make sure that it holds when it returns.

### Functions that only read

Write `const` after the parameters of a function that doesn't change the object:

```cpp
int balance() const { return cents_; }
```

| The caller has | Can call `balance() const` | Can call `withdraw(...)` |
|---|---|---|
| `Account a` | Yes | Yes |
| `const Account& a` | Yes | No, the compiler refuses |

If you forget this `const`, a function that receives a `const Account&` can't even read the balance. Mark every function that only reads.

### The complete program

```cpp
#include <cassert>
#include <iostream>

class Account {
public:
    bool deposit(int cents) {
        if (cents <= 0 || cents > kLimit - cents_) return false;
        cents_ += cents;
        return true;
    }

    bool withdraw(int cents) {
        if (cents <= 0 || cents > cents_) return false;
        cents_ -= cents;
        return true;
    }

    int balance() const { return cents_; }

private:
    static constexpr int kLimit = 100'000'000;   // one constant for the whole class
    int cents_ = 0;                              // invariant: 0 <= cents_ <= kLimit
};

bool can_pay(const Account& account, int cents) {
    return account.balance() >= cents;           // may read, can't change
}

int main() {
    Account a;
    assert(a.deposit(1000));
    assert(a.withdraw(300));
    assert(a.balance() == 700);

    assert(!a.withdraw(5000));                   // refused, nothing changes
    assert(!a.deposit(-50));
    assert(a.balance() == 700);
    assert(can_pay(a, 700) && !can_pay(a, 701));

    std::cout << a.balance() << '\n';
}
```

This program prints `700`. `static` in front of a member means that there is one for the whole class, not one for each object. The check `cents > kLimit - cents_` avoids the overflow that `cents_ + cents > kLimit` could cause.

### Practice

1. In `main`, write `a.cents_ = -5;`. The compiler refuses, because `cents_` is private. Undo it.
2. Remove `const` from `balance`. The error appears in `can_pay`. Undo it.
3. Write a class `Thermostat` that keeps a target between 5 and 30 degrees, with `bool set(int degrees)` and `int target() const`. What should the target be before anyone sets it?

**Further reading:** [Classes](https://en.cppreference.com/w/cpp/language/classes), [Use class if the class has an invariant](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rc-struct)

## Constructors
id: cpp_constructors
minutes: 8
summary: Start every object in a valid state with constructors and initializer lists, and stop unwanted conversions.
concepts: constructors, member initializer lists, explicit, default member initializers, destructors

**Goal:** make sure that an object is valid from its first moment. You need classes from the previous lesson.

A rate limiter needs a capacity. If you create it first and call `set_capacity` afterwards, someone will forget the second step, and every request is refused. A **constructor** runs when the object is created, and it can demand the values the object needs.

### Write a constructor

A constructor has the name of the class and no return type.

```cpp
class Meter {
public:
    explicit Meter(int limit) : limit_(limit) {}
private:
    int limit_;
    int used_ = 0;
};
Meter m(100);
```

| Part | Meaning | Common mistake |
|---|---|---|
| `Meter(int limit)` | You can only create a `Meter` with a limit | Writing `Meter m;`, which no longer compiles |
| `: limit_(limit)` | The **initializer list** gives members their first value | Assigning in the body instead. A `const` or reference member can't be assigned at all. |
| `int used_ = 0;` | Default for members that the list leaves out | Leaving out both, so that an `int` holds a random value |
| `explicit` | An `int` isn't turned into a `Meter` by accident | Leaving it out for a constructor with one parameter |

Members are initialized in the order in which the **class** declares them, whatever the order in the list. If one member's value depends on another, declare the other first. `-Wall` warns when the two orders differ.

### Why `explicit`?

Without it, a constructor with one parameter is also a conversion. A function `void install(const Meter& m)` would accept `install(5)` and create a temporary `Meter` with limit 5. That is rarely what the caller meant. With `explicit`, they have to write `install(Meter(5))`.

### When the arguments are wrong

A constructor can't return `false`. You have three choices:

| Choice | Example | Use it when |
|---|---|---|
| Correct the value | A negative limit becomes 0 | There is an obvious replacement |
| `assert` the rule | `assert(limit >= 0);` | A wrong value is a mistake in the program |
| Throw an exception | Chapter 16 | The value comes from outside |

### At the end of its life

The **destructor**, `~Meter()`, runs when the object goes away. Members such as strings and vectors clean up after themselves, so most classes don't need one. Chapter 11 is about the classes that do.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

// Counts usage up to a fixed limit.
class Meter {
public:
    explicit Meter(const std::string& name, int limit = 100)
        : name_(name), limit_(limit < 0 ? 0 : limit) {}

    // Uses n units, or none if they don't all fit.
    bool use(int n) {
        if (n < 0 || n > left()) return false;
        used_ += n;
        return true;
    }

    int left() const { return limit_ - used_; }
    const std::string& name() const { return name_; }

private:
    std::string name_;
    int limit_;
    int used_ = 0;      // invariant: 0 <= used_ <= limit_
};

int main() {
    Meter mail("mail", 3);
    assert(mail.left() == 3);
    assert(mail.use(2));
    assert(!mail.use(2));                 // only 1 is left
    assert(mail.left() == 1);

    Meter disk("disk");                   // default limit
    assert(disk.left() == 100);
    assert(Meter("broken", -5).left() == 0);

    std::vector<Meter> meters;
    meters.push_back(mail);               // a copy
    meters.emplace_back("api", 10);       // creates the Meter inside the vector
    std::cout << meters[1].name() << ' ' << meters[1].left() << '\n';
}
```

This program prints `api 10`. `emplace_back` takes the arguments of the constructor.

### Practice

1. Write `Meter m;` in `main`. The compiler reports that no constructor matches. Undo it.
2. Swap `name_(name)` and `limit_(...)` in the initializer list. With `-Wall`, the compiler warns that `limit_` "will be initialized after" `name_`. Undo it.
3. Add `void reset()`, which sets the usage back to 0. Does the invariant still hold?

**Further reading:** [Constructors and member initializer lists](https://en.cppreference.com/w/cpp/language/constructor)

## Build a token bucket rate limiter
id: token_bucket
difficulty: medium
minutes: 20
concepts: classes, invariants, integer arithmetic, overflow

APIs limit each client with a token bucket. Implement `class TokenBucket`:

- `TokenBucket(long long capacity, long long rate)`: holds up to `capacity` tokens and gains `rate` tokens per second, continuously. It starts full at time 0.
- `bool allow(long long now_ms, long long cost)`: first add the tokens earned since the last call (or since time 0), capped at `capacity`; then if at least `cost` tokens are available, remove them and return `true`, otherwise remove nothing and return `false`.

Tokens accrue continuously: after 1 ms at `rate = 3` the bucket has gained 0.003 tokens, and those fractions add up. Times never decrease. `1 ≤ capacity ≤ 10⁹`, `1 ≤ rate ≤ 10⁶`, `0 ≤ cost ≤ 10⁹`, `now_ms ≤ 10¹⁴`.

Capacity 2, rate 1: `allow(0, 1)` true, `allow(0, 1)` true, `allow(0, 1)` false, `allow(999, 1)` false, `allow(1000, 1)` true.

### Hints
- Avoid `double`: count in thousandths of a token. One millisecond at `rate` tokens per second adds exactly `rate` thousandths.
- `elapsed * rate` can overflow `long long` (10¹⁴ × 10⁶). The bucket is full after `capacity * 1000 / rate + 1` ms anyway, so cap `elapsed` first.

### Starter
```cpp
class TokenBucket {
public:
    TokenBucket(long long capacity, long long rate) {}
    bool allow(long long now_ms, long long cost) { return false; }
};
```

### Solution
```cpp
#include <algorithm>

class TokenBucket {
public:
    TokenBucket(long long capacity, long long rate)
        : cap_(capacity * 1000), rate_(rate), milli_(cap_) {}

    bool allow(long long now_ms, long long cost) {
        long long elapsed = now_ms - last_;
        last_ = now_ms;
        long long to_full = (cap_ - milli_) / rate_ + 1;     // ms after which the bucket is full
        milli_ = std::min(cap_, milli_ + std::min(elapsed, to_full) * rate_);
        if (milli_ < cost * 1000) return false;
        milli_ -= cost * 1000;
        return true;
    }

private:
    long long cap_;           // capacity in thousandths of a token
    long long rate_;          // thousandths of a token per millisecond
    long long milli_;         // invariant: 0 <= milli_ <= cap_
    long long last_ = 0;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(capacity, rate, ops):
    cap, milli, last, out = capacity * 1000, capacity * 1000, 0, []
    for now, cost in ops:
        milli = min(cap, milli + (now - last) * rate)
        last = now
        if milli >= cost * 1000:
            milli -= cost * 1000
            out.append(True)
        else:
            out.append(False)
    return out


def rand_ops(seed, n, step, cost):
    rng = random.Random(seed)
    t, ops = 0, []
    for _ in range(n):
        t += rng.randrange(step)
        ops.append([t, rng.randrange(cost + 1)])
    return ops


def extra():
    return [{"capacity": c, "rate": r, "ops": rand_ops(s, 200, st, co)}
            for s, (c, r, st, co) in enumerate([(5, 3, 400, 3), (1, 1, 1500, 1), (100, 7, 50, 20), (10, 1000, 3, 4)])]

CASES = [
        [2, 1, [[0, 1], [0, 1], [0, 1], [999, 1], [1000, 1]]],
        [1, 3, [[0, 1], [333, 1], [334, 1], [667, 1], [668, 1]]],
        [10, 1, [[0, 11], [0, 10], [5000, 6], [5000, 0]]],
        [5, 2, [[0, 5], [100000000000000, 5], [100000000000000, 1]]],
        [1000000000, 1000000, [[0, 1000000000], [99999999999999, 1000000000], [99999999999999, 1]]],
        [3, 1, [[0, 3], [500, 1], [999, 1], [1000, 1], [2500, 1], [3000, 1]]],
]


def cases():
    return [dict(zip(['capacity', 'rate', 'ops'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='token_bucket', title='Build a token bucket rate limiter', difficulty='medium',
                   summary='classes, invariants, integer arithmetic, overflow', params=['capacity', 'rate', 'ops'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<long long>(args[0]);
        auto rate = gym::as<long long>(args[1]);
        auto ops = gym::as<std::vector<std::pair<long long, long long>>>(args[2]);
        return gym::timed([&] {
            TokenBucket bucket(capacity, rate);
            std::vector<bool> out;
            for (auto [now, cost] : ops) out.push_back(bucket.allow(now, cost));
            return out;
        });
    });
}
```

### Editorial
The class owns one invariant, `0 ≤ milli_ ≤ cap_`, and `allow` is the only way to change the state, so the invariant can't be broken from outside. Integer thousandths make the arithmetic exact: with `double`, 1/3 tokens per millisecond accumulate rounding error and a request at exactly the refill boundary can flip between allowed and denied. Capping `elapsed` at the time to refill keeps `elapsed * rate` under `cap_ + rate`, so nothing overflows even after a day of silence. Production limiters store the last update time and the token count, exactly these two fields, often in a shared cache keyed by client.

## Overload operators
id: cpp_operators
minutes: 8
summary: Give your own type +, == and <<, so that it reads like a built-in one.
concepts: operator overloading, operator==, operator+=, operator<<, friend

**Goal:** use `+`, `==` and `<<` with your own types. You need classes and constructors.

You store money as a number of cents, and one day someone adds cents to euros. A type `Money` prevents that. But if you have to write `add(multiply(price, 3), shipping)` instead of `price * 3 + shipping`, people go back to plain numbers. C++ lets you define what the operators mean for your type.

### An operator is a function

`a + b` calls the function `operator+(a, b)`. You write it like any other function.

| Operator | Write it as | Returns |
|---|---|---|
| `a += b` | Member function: it changes `a` | `Money&`, the object itself |
| `a + b` | `friend` function that uses `+=` | A new `Money` |
| `a == b` | `friend bool operator==(const Money&, const Money&) = default;` | `true` if all members are equal |
| `out << a` | `friend` function with the stream as first parameter | The stream, so that you can write more |

`*this` is the object that a member function was called on. `return *this;` lets you write `(a += b) += c`.

A **friend** function is written inside the class and may use its private members, but it isn't a member: both operands are ordinary parameters.

`= default` asks the compiler to write the function. For `==` it compares the members one after another, and `!=` follows from it.

### Keep the usual meaning

| Rule | Reason |
|---|---|
| `+` returns a new value and changes neither side | That is what `+` does for numbers |
| `==` compares the values that matter, and `a == a` is always true | Searching and testing rely on it |
| If the meaning isn't obvious, write a named function | `cart + customer` tells the reader nothing |

### The complete program

```cpp
#include <cassert>
#include <iomanip>
#include <iostream>
#include <sstream>

// An amount of money, never negative.
struct Money {
    long long cents = 0;

    Money& operator+=(const Money& other) {
        cents += other.cents;
        return *this;
    }

    friend Money operator+(Money a, const Money& b) {
        a += b;                          // a is a copy
        return a;
    }

    friend Money operator*(const Money& a, int times) {
        return Money{a.cents * times};
    }

    friend bool operator==(const Money&, const Money&) = default;

    friend std::ostream& operator<<(std::ostream& out, const Money& m) {
        return out << m.cents / 100 << '.' << std::setfill('0') << std::setw(2) << m.cents % 100;
    }
};

int main() {
    Money price{1999};
    Money shipping{305};
    Money total = price * 3 + shipping;
    assert(total == Money{6302});
    assert(total != price);
    assert(price.cents == 1999);         // unchanged

    std::ostringstream text;
    text << Money{705};
    assert(text.str() == "7.05");

    std::cout << total << '\n';
}
```

This program prints `63.02`.

### Practice

1. In `operator+`, change `Money a` to `Money& a`. `price * 3 + shipping` no longer compiles, because the result of `price * 3` is a temporary value. Undo it.
2. Try `price + 5`. It doesn't compile, and that is the point: 5 of what?
3. Add `operator-=` and `operator-`. What should happen when the result would be negative?

**Further reading:** [Operator overloading](https://en.cppreference.com/w/cpp/language/operators)

## Put objects in order
id: cpp_ordering
minutes: 8
summary: Define an order for your type with <=>, field by field, and sort with it.
concepts: operator<=>, strong_ordering, default comparison, std::sort

**Goal:** sort objects by several fields, some of them in reverse. You need `operator==` from the previous lesson.

A support team works on tickets in order of priority, oldest first within the same priority. `std::sort` can sort numbers and strings. For your own type, you have to tell it which of two objects comes first.

### One operator for all comparisons

C++20 has the operator `<=>`. It compares two values once and says which comes first.

| `a <=> b` | Means |
|---|---|
| `< 0` | `a` comes before `b` |
| `== 0` | They are equal |
| `> 0` | `a` comes after `b` |

If you define `<=>`, the compiler derives `<`, `<=`, `>` and `>=` from it. The result type is `std::strong_ordering` from `<compare>`.

### Let the compiler write it

```cpp
friend auto operator<=>(const Date&, const Date&) = default;
```

This compares the members in the order of their declaration, and it gives you `==` as well. For a date, declare the year first, then the month, then the day.

### Write it yourself

Do this if the order isn't the declaration order, if a field counts in reverse, or if a field doesn't count at all. Compare field by field, and go on only while they are equal:

```cpp
if (auto c = b.priority <=> a.priority; c != 0) return c;   // reversed: high first
return a.created <=> b.created;
```

`if (auto c = ...; c != 0)` creates `c` and tests it in one line. Exchanging `a` and `b` reverses the order of one field.

When you write `<=>` yourself, also write `==` over the same fields. Otherwise two objects can be "not less, not greater, and not equal".

### Rules for an order

`std::sort` trusts your order. If it contradicts itself, the behavior is undefined.

| Rule | Broken by |
|---|---|
| Never `a < a` | Writing `<=` where `<` is needed |
| If `a < b`, then not `b < a` | Comparing with "one of the fields is smaller" |
| If `a < b` and `b < c`, then `a < c` | Mixing rules that don't fit together |

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <compare>
#include <iostream>
#include <string>
#include <vector>

struct Date {
    int year, month, day;
    friend auto operator<=>(const Date&, const Date&) = default;
};

struct Ticket {
    int priority;
    Date created;
    std::string note;                    // doesn't count for the order

    // The most urgent first, then the oldest.
    friend std::strong_ordering operator<=>(const Ticket& a, const Ticket& b) {
        if (auto c = b.priority <=> a.priority; c != 0) return c;
        return a.created <=> b.created;
    }
    friend bool operator==(const Ticket& a, const Ticket& b) {
        return (a <=> b) == 0;
    }
};

int main() {
    assert((Date{2026, 9, 30} < Date{2026, 10, 1}));
    assert((Date{2026, 1, 1} == Date{2026, 1, 1}));

    std::vector<Ticket> tickets{
        {1, {2026, 3, 1}, "typo"},
        {5, {2026, 3, 9}, "outage"},
        {5, {2026, 3, 2}, "data loss"},
    };
    std::sort(tickets.begin(), tickets.end());
    assert(tickets[1].note == "outage");
    assert(tickets[2].note == "typo");
    std::cout << tickets[0].note << '\n';
}
```

This program prints `data loss`. `tickets.begin()` and `tickets.end()` stand for the range `[first, last)` that you know from pointers. Chapter 8 covers `std::sort` in more detail.

### Practice

1. Declare the members of `Date` as `day, month, year` and write the dates in the first check in that order. The check fails: the 30th now counts as later than the 1st, whatever the month. Undo it.
2. Sort the tickets so that the oldest comes first and the priority decides only between equal dates.
3. Remove `operator==` from `Ticket` and compare two tickets with `==`. The compiler refuses: it writes `==` for you only when `<=>` is defaulted.

**Further reading:** [Default comparisons](https://en.cppreference.com/w/cpp/language/default_comparisons)

## Order semantic versions
id: semver_compare
difficulty: medium
minutes: 22
concepts: classes, operator<=>, operator==, parsing, std::vector

A package manager picks the newest release. Implement `struct Version` with:

- `static Version parse(const std::string& s)` for strings like `1.10.2`, `2.0.0-rc.1` or `1.0.0+build.5`: `MAJOR.MINOR.PATCH`, optionally `-` and a pre-release, optionally `+` and build metadata. Inputs are always well formed.
- Comparisons `<`, `>`, `==` (and the rest) following [Semantic Versioning](https://semver.org/#spec-item-11):
  1. Compare major, minor and patch **numerically**: `1.10.0 > 1.9.0`.
  2. A pre-release is lower than the same version without one: `1.0.0-rc.1 < 1.0.0`.
  3. Pre-releases compare identifier by identifier (split on `.`). Numeric identifiers compare as numbers, others as strings (ASCII), and a numeric one is lower than a non-numeric one. If all shared identifiers are equal, the one with fewer identifiers is lower: `alpha < alpha.1 < alpha.beta < beta < beta.2 < beta.11 < rc.1`.
  4. Build metadata is ignored: `1.0.0+a == 1.0.0+b`.

The grader sorts a list with `std::stable_sort` and compares pairs with `<`, `>` and `==`. Numbers fit in `long long`.

### Hints
- Store `long long major, minor, patch` and `std::vector<std::string> pre`. Drop everything after `+` while parsing.
- Write `friend std::strong_ordering operator<=>(const Version&, const Version&)` by hand, and `operator==` as `(a <=> b) == 0`. A defaulted `==` compares every member, so a stored build string would break rule 4.

### Starter
```cpp
#include <compare>
#include <string>

struct Version {
    static Version parse(const std::string& s) { return {}; }
    friend std::strong_ordering operator<=>(const Version& a, const Version& b) { return std::strong_ordering::equal; }
    friend bool operator==(const Version& a, const Version& b) { return true; }
};
```

### Solution
```cpp
#include <compare>
#include <string>
#include <vector>

struct Version {
    long long major = 0, minor = 0, patch = 0;
    std::vector<std::string> pre;

    static Version parse(const std::string& text) {
        std::string s = text.substr(0, text.find('+'));
        Version v;
        std::size_t dash = s.find('-');
        std::string core = s.substr(0, dash);
        std::size_t d1 = core.find('.'), d2 = core.find('.', d1 + 1);
        v.major = std::stoll(core.substr(0, d1));
        v.minor = std::stoll(core.substr(d1 + 1, d2 - d1 - 1));
        v.patch = std::stoll(core.substr(d2 + 1));
        if (dash != std::string::npos) {
            std::string rest = s.substr(dash + 1);
            std::size_t pos = 0;
            while (true) {
                std::size_t dot = rest.find('.', pos);
                v.pre.push_back(rest.substr(pos, dot - pos));
                if (dot == std::string::npos) break;
                pos = dot + 1;
            }
        }
        return v;
    }

    static bool numeric(const std::string& id) {
        for (char c : id) if (c < '0' || c > '9') return false;
        return true;
    }

    static std::strong_ordering compare_id(const std::string& a, const std::string& b) {
        bool na = numeric(a), nb = numeric(b);
        if (na && nb) return std::stoll(a) <=> std::stoll(b);
        if (na != nb) return na ? std::strong_ordering::less : std::strong_ordering::greater;
        return a.compare(b) <=> 0;
    }

    friend std::strong_ordering operator<=>(const Version& a, const Version& b) {
        if (auto c = a.major <=> b.major; c != 0) return c;
        if (auto c = a.minor <=> b.minor; c != 0) return c;
        if (auto c = a.patch <=> b.patch; c != 0) return c;
        if (a.pre.empty() || b.pre.empty()) return b.pre.size() <=> a.pre.size();   // a release sorts last
        for (std::size_t i = 0; i < a.pre.size() && i < b.pre.size(); ++i)
            if (auto c = compare_id(a.pre[i], b.pre[i]); c != 0) return c;
        return a.pre.size() <=> b.pre.size();
    }

    friend bool operator==(const Version& a, const Version& b) { return (a <=> b) == 0; }
};
```

### Files
```python file=problem.py
import functools
import random

from gymkit.spec import Problem


def parse(s):
    s = s.split("+", 1)[0]
    core, _, pre = s.partition("-")
    return [int(x) for x in core.split(".")], pre.split(".") if pre else []


def cmp_id(a, b):
    na, nb = a.isdigit(), b.isdigit()
    if na and nb:
        return (int(a) > int(b)) - (int(a) < int(b))
    if na != nb:
        return -1 if na else 1
    return (a > b) - (a < b)


def cmp(x, y):
    (cx, px), (cy, py) = parse(x), parse(y)
    if cx != cy:
        return -1 if cx < cy else 1
    if not px or not py:
        return (len(py) > len(px)) - (len(py) < len(px))
    for a, b in zip(px, py):
        c = cmp_id(a, b)
        if c:
            return c
    return (len(px) > len(py)) - (len(px) < len(py))


def reference(versions, pairs):
    ordered = sorted(versions, key=functools.cmp_to_key(cmp))
    out = []
    for i, j in pairs:
        c = cmp(versions[i], versions[j])
        out.append([c < 0, c > 0, c == 0])
    return [ordered, out]


SPEC = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11",
        "1.0.0-rc.1", "1.0.0"]


def extra():
    rng = random.Random(4)
    pool = SPEC + ["1.10.0", "1.9.0", "1.9.0+exp.sha.5114f85", "2.0.0-rc.1+b7", "2.0.0", "0.0.1", "10.0.0-1",
                   "10.0.0-01a", "10.0.0-x.7.z.92", "1.0.0-alpha+001", "1.0.0+20130313144700", "2.0.0-rc.1"]
    out = []
    for _ in range(4):
        vs = rng.sample(pool, 12)
        out.append({"versions": vs, "pairs": [[rng.randrange(12), rng.randrange(12)] for _ in range(30)]})
    return out

CASES = [
        [list(reversed(SPEC)), [[i, j] for i in range(8) for j in range(8)]],
        [["1.10.0", "1.9.0", "1.9.10", "1.9.9"], [[0, 1], [2, 3], [1, 3]]],
        [["1.0.0+a", "1.0.0+b", "1.0.0"], [[0, 1], [0, 2], [1, 0]]],
        [["1.0.0-2", "1.0.0-10", "1.0.0-a", "1.0.0-10a", "1.0.0-Z"], [[0, 1], [1, 2], [2, 3], [3, 4], [4, 2]]],
        [["9223372036854775807.0.0", "9223372036854775806.0.0"], [[0, 1]]],
        [["0.0.0-0", "0.0.0"], [[0, 1], [1, 0], [0, 0]]],
]


def cases():
    return [dict(zip(['versions', 'pairs'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='semver_compare', title='Order semantic versions', difficulty='medium',
                   summary='classes, operator<=>, operator==, parsing, std::vector', params=['versions', 'pairs'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto versions = gym::as<std::vector<std::string>>(args[0]);
        auto pairs = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        return gym::timed([&] {
            std::vector<std::pair<Version, std::string>> items;
            for (const auto& s : versions) items.emplace_back(Version::parse(s), s);
            std::stable_sort(items.begin(), items.end(),
                             [](const auto& a, const auto& b) { return a.first < b.first; });
            std::vector<std::string> ordered;
            for (const auto& item : items) ordered.push_back(item.second);
            std::vector<std::vector<bool>> out;
            for (auto [i, j] : pairs) {
                Version a = Version::parse(versions[i]), b = Version::parse(versions[j]);
                out.push_back({a < b, a > b, a == b});
            }
            return std::make_pair(ordered, out);
        });
    });
}
```

### Editorial
Comparing version strings as text puts `1.10.0` before `1.9.0`, which is the bug this format exists to prevent. Parsing into numbers and identifier lists once makes the comparison a field-by-field walk, and a hand-written `operator<=>` keeps all the rules in one function. Deriving `==` from `<=>` keeps the two consistent: a defaulted `==` here would compare the identifier strings, where `"1.0.0+a"` and `"1.0.0+b"` are equal only because the build was dropped while parsing. Python's `sorted` is stable like `std::stable_sort`, so equal versions keep their input order in both.

## Chapter 6 review
id: cpp_classes_review
minutes: 5
summary: How to design a class on one page, from its rule to its functions.
concepts: review, class design, invariants

**Goal:** design a small class from a description. The next lab combines this chapter with vectors and strings.

### Choose the tool

| You need to | Use | Check |
|---|---|---|
| Group values without a rule | `struct` | |
| Keep a rule about the values | `class` with private members | Can you say the rule in one sentence? |
| Require values at the start | A constructor with an initializer list | `explicit` for one parameter? |
| Read without changing | A `const` member function | |
| Compare all members | `= default` | Is the declaration order the right order? |
| Compare some members, or in reverse | Your own `<=>` and `==` | Do both use the same fields? |
| Write an object to a stream | `friend std::ostream& operator<<` | Does it return the stream? |

### From a description to a class

1. **Write the calls first.** What does the code that uses the class look like? That gives you the public functions.
2. **Write the invariant as a comment** next to the private members, for example "sorted, best first, at most `capacity_` entries".
3. **Check every function against it.** It may break the invariant for a moment, but it must hold again at every `return`.
4. **Keep the rule in one place.** If two functions need the same comparison, give it a name or an operator.

An invariant also makes functions shorter. If the entries are always sorted, no function has to sort them.

## Keep a scoreboard
id: scoreboard
difficulty: medium
minutes: 22
summary: Write a class that keeps the best score of each player, in order and with limited room.
concepts: mixed practice

A game shows its best players. Write `class Scoreboard`:

- `explicit Scoreboard(std::size_t capacity)` creates an empty board for at most `capacity` players. The capacity can be 0.
- `bool submit(const std::string& name, int score)` reports a result. It returns `true` if the board changed.
- `std::vector<std::string> lines() const` returns one line for each player on the board, such as `"ana 30"`, best first.

The rules:

- Each player is on the board at most once, with their best score. A result that isn't higher than the one already on the board changes nothing.
- A higher score comes first. Players with equal scores are in alphabetical order, as `<` compares strings.
- When there are more players than the capacity allows, the last one leaves the board. A player who has left is forgotten and can come back with any score that is good enough.

With capacity 2:

| Call | Returns | `lines()` afterwards |
|---|---|---|
| `submit("bo", 20)` | `true` | `bo 20` |
| `submit("cy", 20)` | `true` | `bo 20`, `cy 20` |
| `submit("cy", 15)` | `false` | `bo 20`, `cy 20` |
| `submit("ana", 20)` | `true` | `ana 20`, `bo 20` |
| `submit("cy", 20)` | `false` | `ana 20`, `bo 20` |

### Hints
- What is always true about the entries between two calls? Write it down as a comment next to your private members.
- Give an entry its own type with a comparison that says which of two entries is better.
- Add the entry at the end or change its score, then exchange it with its neighbour while it is better. After that, remove the last entry if there are too many.

### Starter
```cpp
#include <string>
#include <vector>

class Scoreboard {
public:
    explicit Scoreboard(std::size_t capacity) {}

    bool submit(const std::string& name, int score) { return false; }

    std::vector<std::string> lines() const { return {}; }
};
```

### Solution
```cpp
#include <string>
#include <utility>
#include <vector>

struct Entry {
    std::string name;
    int score;

    // Smaller means better, so the best entry comes first.
    friend bool operator<(const Entry& a, const Entry& b) {
        if (a.score != b.score) return a.score > b.score;
        return a.name < b.name;
    }
};

class Scoreboard {
public:
    explicit Scoreboard(std::size_t capacity) : capacity_(capacity) {}

    bool submit(const std::string& name, int score) {
        std::size_t i = 0;
        while (i < entries_.size() && entries_[i].name != name) ++i;
        if (i == entries_.size()) {
            entries_.push_back({name, score});
        } else if (score > entries_[i].score) {
            entries_[i].score = score;
        } else {
            return false;
        }
        while (i > 0 && entries_[i] < entries_[i - 1]) {
            std::swap(entries_[i], entries_[i - 1]);
            --i;
        }
        if (entries_.size() > capacity_) entries_.pop_back();
        return i < capacity_;               // false if the new entry was the one that left
    }

    std::vector<std::string> lines() const {
        std::vector<std::string> out;
        for (const Entry& e : entries_) out.push_back(e.name + " " + std::to_string(e.score));
        return out;
    }

private:
    std::size_t capacity_;
    std::vector<Entry> entries_;            // best first, one per name, at most capacity_
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

BIG = 2**31 - 1


def reference(capacity, results):
    board, out = {}, []
    ranked = lambda: sorted(board.items(), key=lambda entry: (-entry[1], entry[0]))
    for name, score in results:
        before = dict(board)
        if name not in board or score > board[name]:
            board[name] = score
            for loser, _ in ranked()[capacity:]:
                del board[loser]
        out.append([board != before, [f"{who} {points}" for who, points in ranked()]])
    return out


CASES = [
    [2, [["bo", 20], ["cy", 20], ["cy", 15], ["ana", 20], ["cy", 20]]],
    [0, [["ana", 1], ["bo", 2]]],
    [1, [["ana", 5], ["ana", 5], ["ana", 6], ["bo", 6], ["bo", 7], ["ana", 6]]],
    [3, [["a", 1], ["b", 2], ["c", 3], ["a", 4], ["b", 4], ["c", 4]]],
    [3, [["a", 3], ["b", 2], ["c", 1], ["d", 0], ["d", 2], ["c", 2]]],
    [3, [["x", -5], ["y", -BIG - 1], ["z", BIG], ["y", 0]]],
    [5, []],
    [4, [["Zoe", 9], ["adam", 9], ["Bo", 9]]],
]


def cases():
    rng = random.Random(12)
    out = [{"capacity": capacity, "results": results} for capacity, results in CASES]
    for _ in range(20):
        names = rng.sample(["ana", "bo", "cy", "di", "ed", "flo", "gus", "hal"], rng.randrange(2, 9))
        results = [[rng.choice(names), rng.randrange(-3, 12)] for _ in range(40)]
        out.append({"capacity": rng.randrange(1, 7), "results": results})
    return out


def build():
    return Problem(slug='scoreboard', title='Keep a scoreboard', difficulty='medium', summary='mixed practice',
                   params=['capacity', 'results'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<std::size_t>(args[0]);
        auto results = gym::as<std::vector<std::pair<std::string, int>>>(args[1]);
        return gym::timed([&] {
            Scoreboard board(capacity);
            const Scoreboard& view = board;
            std::vector<std::pair<bool, std::vector<std::string>>> out;
            for (const auto& [name, score] : results) {
                bool changed = board.submit(name, score);
                out.emplace_back(changed, view.lines());
            }
            return out;
        });
    });
}
```

### Editorial
The invariant does most of the work: the entries are sorted, each name occurs once, and there are at most `capacity_` of them. `lines` can therefore write the entries as they are, and the last one is always the one to remove.

`submit` breaks the order for a moment. Only one entry can be in the wrong place, and it can only move towards the front: a new entry starts at the end, and a changed score is always higher. Exchanging it with its neighbour until it fits restores the order without sorting everything again.

`Entry` has the comparison, so the rule "higher score first, then the name" is written once. The score is reversed there with `>`. Negating it, as in `-a.score < -b.score`, overflows for the smallest `int`.

The return value needs care. A new entry can be the one that is removed right away, and then the board hasn't changed. That is the case exactly when it ended at index `capacity_`. The same test covers a capacity of 0.

A changed score can't push anyone off the board, because the number of players stays the same.

# 7 · Standard containers
`vector` by default; hash maps, sets, heaps and lists when the access pattern asks for them.

## Choosing a container
id: cpp_containers
minutes: 9
summary: What the standard containers are good at, what their operations cost, and how to test membership with a set.
concepts: vector, deque, set, unordered_set, big-O, amortized cost

**Goal:** choose a container by the operation you repeat most. You need `std::vector` and iterators as a pair of positions, `begin()` and `end()`.

A service gets 500 000 request ids and has to skip the ones it has already seen. With a vector, each check walks through all earlier ids: on average 250 000 comparisons, for each of 500 000 requests. That takes minutes. With a different container, each check takes a few steps, and the whole job takes milliseconds.

A **container** is a type that stores many values of one type. All of them know their `size()`, and you can walk through all but the adapters with `for`. They differ in how they arrange the values in memory, and that decides what is fast.

### What a cost means

The **cost** tells you how the work grows with the number of elements `n`.

| Cost | Work for 1 000 000 elements | Example |
|---|---|---|
| O(1), constant | A few steps, whatever `n` is | `v[i]` |
| O(log n), logarithmic | About 20 steps | A lookup in a sorted structure |
| O(n), linear | Up to 1 000 000 steps | Searching an unsorted vector |

An O(n) operation is fine once. Inside a loop over `n` elements, it becomes O(n²).

`push_back` is **amortized** O(1): now and then a full vector moves to a bigger block, which takes O(n), but that is so rare that the average per call stays constant.

### The containers

| Container | Arrangement | Fast | Slow |
|---|---|---|---|
| `vector` | One block | `v[i]`, add or remove at the end | Insert or remove elsewhere: O(n) |
| `array` | One block, fixed size | `a[i]` | Can't grow |
| `deque` | Several blocks | `d[i]`, add or remove at both ends | Insert or remove in the middle: O(n) |
| `unordered_set`, `unordered_map` | Hash table | Find, insert, erase by key: O(1) on average | No useful order |
| `set`, `map` | Sorted tree | Find, insert, erase by key: O(log n), sorted order | More memory per element |
| `priority_queue` | Heap | Read the top O(1), add or remove it O(log n) | Anything but the top |
| `list` | Linked nodes | Insert or erase at a known position: O(1) | Reach a position: O(n) |

A set stores values. A map stores a value for each key. The rest of this chapter covers them one by one.

**Start with `vector`.** Its elements lie next to each other in memory, which processors read very quickly. For a few dozen elements, a simple search in a vector is often the fastest choice. Change the container when you repeat an operation that is slow on a vector and the data can be large.

### Sets answer "have I seen this?"

Each value is in a set at most once.

| Operation | Result |
|---|---|
| `s.insert(x)` | A pair: an iterator to the element, and `true` if it is new |
| `s.contains(x)` | `true` if `x` is in the set (C++20) |
| `s.erase(x)` | The number of removed elements, 0 or 1 |
| `s.reserve(n)` | Prepares room for `n` elements (only `unordered_set`) |

`insert` checks and adds in one step. So `if (s.insert(x).second)` means "if `x` is new", and you don't need `contains` before it.

A `std::set` walks its values in sorted order. The order of a `std::unordered_set` is unspecified and can change from one library to the next. Never let your output depend on it.

### The complete program

```cpp
#include <cassert>
#include <deque>
#include <iostream>
#include <set>
#include <string>
#include <unordered_set>
#include <vector>

// The first host that occurs a second time, or "" if there is none.
std::string first_repeated(const std::vector<std::string>& hosts) {
    std::unordered_set<std::string> seen;
    for (const std::string& host : hosts) {
        if (!seen.insert(host).second) return host;
    }
    return "";
}

int main() {
    assert(first_repeated({"db", "web", "web", "db"}) == "web");
    assert(first_repeated({"db", "web"}) == "");

    std::set<int> ports{443, 80, 443, 22};
    assert(ports.size() == 3);           // 443 is stored once
    assert(ports.contains(80));
    assert(ports.erase(8080) == 0);      // it wasn't there

    std::deque<int> last_samples{7, 8, 9};
    last_samples.push_back(10);          // the newest goes in at the back
    last_samples.pop_front();            // the oldest leaves at the front
    assert(last_samples.front() == 8);

    for (int port : ports) std::cout << port << ' ';
    std::cout << '\n';
}
```

This program prints `22 80 443`.

### Practice

1. Change `ports` to a `std::unordered_set<int>`. The program still compiles, but the order of the output is no longer promised.
2. Write `first_repeated` with a `std::vector` instead of a set. How many comparisons does it need for 1000 different hosts? (499 500: each host is compared with all earlier ones.)
3. Which container fits a list of undo steps that is limited to 100? New steps go in at one end, and old ones leave at the other.

**Further reading:** [Containers library](https://en.cppreference.com/w/cpp/container), [Use vector by default](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rsl-vector)

## Drop repeated request ids
id: dedupe_ids
difficulty: easy
minutes: 10
concepts: unordered_set, vector, reserve

A retrying client resends requests with the same id. Return the ids in the order they first appeared, each once. There can be 500 000 ids.

`[7, 3, 7, 1, 3]` gives `[7, 3, 1]`.

### Hints
- `std::unordered_set<long long> seen;` and `seen.insert(id).second` is `true` only the first time.
- `std::find` on the output vector makes the loop quadratic.

### Starter
```cpp
#include <vector>

std::vector<long long> solve(const std::vector<long long>& ids) {
    return ids;
}
```

### Solution
```cpp
#include <unordered_set>
#include <vector>

std::vector<long long> solve(const std::vector<long long>& ids) {
    std::unordered_set<long long> seen;
    seen.reserve(ids.size());
    std::vector<long long> out;
    for (long long id : ids) {
        if (seen.insert(id).second) out.push_back(id);
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(ids):
    seen, out = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out

def big(seed=0):
    rng = random.Random(seed)
    return {"ids": [rng.randrange(200_000) for _ in range(500_000)]}


def extra():
    rng = random.Random(7)
    return [{"ids": [rng.randrange(600_000) for _ in range(1_000_000)], "_name": "1M ids, ~500k distinct"}]

CASES = [
        [[7, 3, 7, 1, 3]],
        [[]],
        [[5, 5, 5]],
        [[-1, 1, -1, 0]],
        [[9223372036854775807, -9223372036854775808, 9223372036854775807]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['ids'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='dedupe_ids', title='Drop repeated request ids', difficulty='easy',
                   summary='unordered_set, vector, reserve', params=['ids'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 150})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto ids = gym::as<std::vector<long long>>(args[0]);
        return gym::timed([&] { return solve(ids); });
    });
}
```

### Editorial
`insert` returns a pair of an iterator and a `bool` that says whether the element was new, so one hash lookup both tests and records. `reserve` avoids rehashing as the set grows. O(n) expected time; sorting would lose the original order.

## Count and look up with a map
id: cpp_maps
minutes: 9
summary: Store a value for each key, look it up without inserting by accident, and rank the results.
concepts: unordered_map, operator[], find, structured bindings, sort, lambda

**Goal:** count things by name and rank the counts. You need sets and `std::pair`.

A log has one line for each request, and you want to know which host gets the most. You need a counter for each host, but you don't know the hosts in advance. A **map** stores one value for each key: here, a number for each name.

`std::unordered_map<std::string, int>` maps strings to numbers. Finding a key takes O(1) on average, however many there are.

### Read and write

| Expression | If the key is there | If the key is missing |
|---|---|---|
| `m[key]` | Its value, which you can change | **Inserts** the key with 0 (or an empty value) |
| `m.at(key)` | Its value | Throws `std::out_of_range` |
| `m.contains(key)` | `true` | `false` |
| `m.find(key)` | An iterator to the entry | `m.end()` |
| `m.erase(key)` | Removes the entry, returns 1 | Returns 0 |

Inserting 0 is just right for counting: `++m[key]` works for the first occurrence, too. It is wrong for a question. `if (m["queue"] > 0)` adds an entry `queue` to the map. Use `contains` or `find` to ask.

With `find`, you look up the key once and then use the entry:

```cpp
auto it = hits.find("db");
if (it != hits.end()) std::cout << it->second;
```

An entry is a pair: `it->first` is the key and `it->second` is the value. In a loop, name both parts: `for (const auto& [host, count] : hits)`.

### Rank the entries

A map can't be sorted by value. Copy the entries into a vector of pairs and sort that:

```cpp
std::vector<std::pair<std::string, int>> rows(hits.begin(), hits.end());
```

`std::sort` needs to know which of two rows comes first. Pass it a function as the third argument. A **lambda** is a function without a name, written where you need it:

```cpp
[](const auto& a, const auto& b) { return a.second > b.second; }
```

| Part | Meaning |
|---|---|
| `[]` | Starts the lambda. Chapter 8 shows what can go inside. |
| `(const auto& a, const auto& b)` | Two parameters. The compiler works out their type. |
| `{ return ...; }` | `true` if `a` comes before `b` |

Rows with equal counts come out in an unspecified order. Always add a second rule, such as the name, so that the result is the same every time. The rules for an order from chapter 6 apply here as well: for two equal rows, return `false`.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

int main() {
    std::vector<std::string> requests{"db", "web", "db", "cache", "web", "db", "api"};

    std::unordered_map<std::string, int> hits;
    for (const std::string& host : requests) ++hits[host];
    assert(hits.at("db") == 3);
    assert(hits.size() == 4);

    assert(!hits.contains("queue"));
    assert(hits.size() == 4);            // asking didn't add anything

    std::vector<std::pair<std::string, int>> rows(hits.begin(), hits.end());
    std::sort(rows.begin(), rows.end(), [](const auto& a, const auto& b) {
        if (a.second != b.second) return a.second > b.second;   // more hits first
        return a.first < b.first;                               // then by name
    });
    assert(rows.back().first == "cache");

    for (const auto& [host, count] : rows) std::cout << host << '=' << count << ' ';
    std::cout << '\n';
}
```

This program prints `db=3 web=2 api=1 cache=1`.

### Practice

1. Replace `!hits.contains("queue")` with `hits["queue"] == 0`. The check passes, but the next one fails: the map now has 5 entries. Undo it.
2. Make `hits` a `const` map in a function `int count_of(const std::unordered_map<std::string, int>& hits, const std::string& host)`. `hits[host]` doesn't compile there, because it might insert. Return 0 for an unknown host with `find`.
3. If you only need the best three rows, `std::partial_sort(rows.begin(), rows.begin() + 3, rows.end(), order)` sorts only those. Print them.

**Further reading:** [`std::unordered_map`](https://en.cppreference.com/w/cpp/container/unordered_map), [Lambda expressions](https://en.cppreference.com/w/cpp/language/lambda)

## Rank words by frequency
id: word_freq
difficulty: easy
minutes: 15
concepts: unordered_map, vector, sort, istringstream

Return the `k` most frequent words in `text` as `(word, count)` pairs, highest count first, ties alphabetical. Words are separated by whitespace; lowercase ASCII letters before counting (`std::tolower` on `unsigned char`). Return fewer pairs if there are fewer words.

`("b a B c a", 2)` gives `[("a", 2), ("b", 2)]`.

### Hints
- `std::istringstream in(text); std::string w; while (in >> w)` reads whitespace-separated words.
- Count in `std::unordered_map<std::string, int>`, copy to a `std::vector<std::pair<std::string, int>>`, then `std::sort` with a lambda comparator.
- `std::partial_sort` sorts only the first `k` elements.

### Starter
```cpp
#include <string>
#include <utility>
#include <vector>

std::vector<std::pair<std::string, int>> solve(const std::string& text, int k) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <cctype>
#include <sstream>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

std::vector<std::pair<std::string, int>> solve(const std::string& text, int k) {
    std::unordered_map<std::string, int> counts;
    std::istringstream in(text);
    std::string word;
    while (in >> word) {
        for (char& c : word) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        ++counts[word];
    }
    std::vector<std::pair<std::string, int>> ranked(counts.begin(), counts.end());
    auto n = std::min<std::size_t>(ranked.size(), static_cast<std::size_t>(k));
    std::partial_sort(ranked.begin(), ranked.begin() + n, ranked.end(), [](const auto& a, const auto& b) {
        return a.second != b.second ? a.second > b.second : a.first < b.first;
    });
    ranked.resize(n);
    return ranked;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(text, k):
    counts = {}
    for w in text.split():
        w = "".join(c.lower() if "A" <= c <= "Z" else c for c in w)
        counts[w] = counts.get(w, 0) + 1
    return [[w, n] for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]

CASES = [
        ["b a B c a", 2],
        ["", 3],
        ["one", 0],
        ["x y z", 5],
        ["The the THE end\tend\nend", 1],
        ["zz aa zz aa mm", 3],
        ["GET /a GET /b get", 2],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['text', 'k'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='word_freq', title='Rank words by frequency', difficulty='easy',
                   summary='unordered_map, vector, sort, istringstream', params=['text', 'k'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        auto k = gym::as<int>(args[1]);
        return gym::timed([&] { return solve(text, k); });
    });
}
```

### Editorial
`operator[]` on an unordered map inserts a zero for a new key, so `++counts[word]` counts in one line. The comparator returns `true` when `a` goes before `b`: higher count first, then smaller word. `partial_sort` costs O(n log k) instead of O(n log n). Passing a plain `char` to `std::tolower` is undefined for negative values, hence the cast to `unsigned char`.

## Find the nearest key in a sorted map
id: cpp_sorted_maps
minutes: 8
summary: Use std::map to find the entry before or after a key, and to walk a range of keys.
concepts: std::map, lower_bound, upper_bound, std::prev, range queries

**Goal:** answer questions about keys that aren't in the map. You need `find` and iterators.

A price changes at certain times: 100 from 9:00, 103 from 9:40 and 101 from 10:15. What was the price at 10:00? There is no entry for 10:00. You need the last entry at or before it. A hash table can't help, because it only knows whether a key is there. `std::map` keeps its keys sorted, so it can also find the neighbours of a key, in O(log n).

### Two searches

<figure>
<svg viewBox="0 0 560 150" width="560" role="img" aria-label="Keys 540, 580 and 615 on a line. lower_bound(580) points to 580. upper_bound(580) points to 615. Both searches for 600 point to 615, and the entry before that is 580." style="max-width:100%;height:auto">
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="90" y="80">540</text><text x="230" y="80">580</text><text x="370" y="80">615</text><text x="500" y="80">end()</text>
</g>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<rect x="50" y="58" width="80" height="34"/><rect x="190" y="58" width="80" height="34"/><rect x="330" y="58" width="80" height="34"/><rect x="460" y="58" width="80" height="34" stroke-dasharray="4 4"/>
<path d="M230 30V54M225 47l5 7 5-7M370 30V54M365 47l5 7 5-7"/>
<path d="M370 118V96M365 103l5-7 5 7"/>
</g>
<g font-family="sans-serif" font-size="13" fill="currentColor" stroke="none" text-anchor="middle">
<text x="215" y="22">lower_bound(580)</text><text x="370" y="22">upper_bound(580)</text><text x="370" y="136">both searches for 600</text>
</g>
</svg>
<figcaption>Times in minutes since midnight. Both functions return an iterator, or <code>end()</code> if no key is large enough.</figcaption>
</figure>

| Call | Finds the first entry with |
|---|---|
| `m.lower_bound(k)` | a key **at or after** `k` |
| `m.upper_bound(k)` | a key **after** `k` |

They differ only if `k` itself is in the map.

### Four questions

| Question | Answer | First check |
|---|---|---|
| First entry at or after `k`? | `it = m.lower_bound(k)` | `it != m.end()` |
| First entry after `k`? | `it = m.upper_bound(k)` | `it != m.end()` |
| Last entry at or before `k`? | `std::prev(m.upper_bound(k))` | `m.upper_bound(k) != m.begin()` |
| Last entry before `k`? | `std::prev(m.lower_bound(k))` | `m.lower_bound(k) != m.begin()` |

`std::prev(it)` returns the position before `it`. Nothing comes before `begin()`, so check for it first. `std::next(it)` is the position after `it`.

To walk all entries with keys in `[from, to)`, start at `lower_bound(from)` and stop at `lower_bound(to)`.

Call the member function `m.lower_bound(k)`. The general `std::lower_bound(m.begin(), m.end(), ...)` has to step through a map one entry at a time, which makes it O(n).

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <iterator>
#include <map>

// The price at a time, or -1 before the first price.
int price_at(const std::map<int, int>& prices, int minute) {
    auto after = prices.upper_bound(minute);
    if (after == prices.begin()) return -1;
    return std::prev(after)->second;
}

int main() {
    std::map<int, int> prices{{615, 101}, {540, 100}, {580, 103}};

    assert(price_at(prices, 600) == 103);
    assert(price_at(prices, 580) == 103);    // exactly at the change
    assert(price_at(prices, 700) == 101);    // after the last change
    assert(price_at(prices, 539) == -1);

    int changes = 0;
    for (auto it = prices.lower_bound(540); it != prices.lower_bound(600); ++it) ++changes;
    assert(changes == 2);

    for (const auto& [minute, price] : prices) std::cout << minute << '=' << price << ' ';
    std::cout << '\n';
}
```

This program prints `540=100 580=103 615=101`, sorted by key.

### Practice

1. In `price_at`, use `lower_bound` instead of `upper_bound`. Which check fails, and why? (The one for 580: `lower_bound` finds the entry for 580 itself, and `prev` steps back too far.) Undo it.
2. Remove the check for `begin()`. The program may still seem to work, because stepping before the first entry is undefined behavior. Undo it.
3. Write `int minutes_until_change(const std::map<int, int>& prices, int minute)`. It returns -1 if no change follows.

**Further reading:** [`std::map::lower_bound`](https://en.cppreference.com/w/cpp/container/map/lower_bound), [`std::prev`](https://en.cppreference.com/w/cpp/iterator/prev)

## Keep the best k with a heap
id: cpp_heaps
minutes: 7
summary: Always know the largest or smallest element, and keep the best k of a long stream.
concepts: priority_queue, heap, std::greater, top-k

**Goal:** keep the best few elements of a stream that is too long to store. You need `std::vector` and the cost table.

Prices come in all day, and you want the three cheapest at any time. Sorting all prices after each new one is a waste: you never need the order of the others. You only have to know which price leaves the list when a better one arrives.

A **heap** keeps one element ready, the top one. In C++, it is called `std::priority_queue`, from `<queue>`.

| Operation | Effect | Cost |
|---|---|---|
| `q.push(x)` | Adds an element | O(log n) |
| `q.top()` | Reads the top element | O(1) |
| `q.pop()` | Removes the top element and returns nothing | O(log n) |
| `q.size()`, `q.empty()` | As for a vector | O(1) |

`top` and `pop` need at least one element. You can't walk through a `priority_queue` or search it.

### Which element is on top?

| Type | On top |
|---|---|
| `std::priority_queue<int>` | The largest |
| `std::priority_queue<int, std::vector<int>, std::greater<int>>` | The smallest |

The second argument says where the heap keeps its elements. You have to write it to reach the third one, the comparison. For pairs, the first part counts, then the second.

### Keep the best k

Put the **worst of the kept elements on top**, because that is the one to replace. Here are the three cheapest of 50, 20, 80, 10, 60, 30, with the largest on top:

| New price | After `push` | More than 3? | Kept |
|---|---|---|---|
| 50, 20, 80 | 80, 50, 20 | No | 80, 50, 20 |
| 10 | **80**, 50, 20, 10 | Remove 80 | 50, 20, 10 |
| 60 | **60**, 50, 20, 10 | Remove 60 | 50, 20, 10 |
| 30 | **50**, 30, 20, 10 | Remove 50 | 30, 20, 10 |

This looks the wrong way round at first: to keep the **smallest**, you need the **largest** on top, and the other way round.

For `n` elements, this takes O(n log k) time and room for only `k + 1` elements.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <queue>
#include <vector>

// The k smallest prices, cheapest first.
std::vector<int> cheapest(const std::vector<int>& prices, std::size_t k) {
    std::priority_queue<int> kept;       // the most expensive one is on top
    for (int price : prices) {
        kept.push(price);
        if (kept.size() > k) kept.pop();
    }
    std::vector<int> out;
    while (!kept.empty()) {
        out.push_back(kept.top());
        kept.pop();
    }
    std::reverse(out.begin(), out.end());
    return out;
}

int main() {
    std::priority_queue<int, std::vector<int>, std::greater<int>> deadlines;
    for (int minute : {40, 15, 30}) deadlines.push(minute);
    assert(deadlines.top() == 15);       // the next one
    deadlines.pop();
    assert(deadlines.top() == 30);

    assert((cheapest({50, 20, 80, 10, 60, 30}, 3) == std::vector<int>{10, 20, 30}));
    assert((cheapest({5, 4}, 3) == std::vector<int>{4, 5}));
    assert(cheapest({5, 4}, 0).empty());

    for (int price : cheapest({50, 20, 80, 10, 60, 30}, 3)) std::cout << price << ' ';
    std::cout << '\n';
}
```

This program prints `10 20 30`. The elements leave the heap with the worst first, so `cheapest` reverses them at the end.

### Practice

1. Remove the `std::reverse`. Which check fails first? (The one with six prices. The result is 30, 20, 10.) Undo it.
2. Change `kept.size() > k` to `kept.size() >= k`. The function now keeps only `k - 1` prices, and `k = 0` still works. Undo it.
3. Before `push`, test whether the price can be among the best `k` at all. How does that help with a long stream?

**Further reading:** [`std::priority_queue`](https://en.cppreference.com/w/cpp/container/priority_queue)

## Keep the k slowest requests
id: top_k_latency
difficulty: medium
minutes: 15
concepts: priority_queue, greater, heaps

A tracing agent keeps the `k` slowest request latencies from a stream too large to sort. Return them sorted from slowest to fastest. `k` is at least 1; return everything if there are fewer than `k`.

`([5, 1, 9, 3, 9], 3)` gives `[9, 9, 5]`.

### Hints
- A **min**-heap of size `k`: `std::priority_queue<int, std::vector<int>, std::greater<int>>`. Its `top()` is the fastest of the kept latencies.
- Push each latency; when the heap holds more than `k`, `pop()` the smallest.
- Pop everything at the end and reverse.

### Starter
```cpp
#include <vector>

std::vector<int> solve(const std::vector<int>& latencies, int k) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <functional>
#include <queue>
#include <vector>

std::vector<int> solve(const std::vector<int>& latencies, int k) {
    std::priority_queue<int, std::vector<int>, std::greater<int>> heap;
    for (int x : latencies) {
        heap.push(x);
        if (static_cast<int>(heap.size()) > k) heap.pop();
    }
    std::vector<int> out;
    while (!heap.empty()) {
        out.push_back(heap.top());
        heap.pop();
    }
    std::reverse(out.begin(), out.end());
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(latencies, k):
    return sorted(latencies, reverse=True)[:k]

def big(seed=0):
    rng = random.Random(seed)
    return {"latencies": [rng.randrange(10**9) for _ in range(1_000_000)], "k": 100}

CASES = [
        [[5, 1, 9, 3, 9], 3],
        [[], 2],
        [[4], 5],
        [[2, 2, 2], 2],
        [[-5, -1, -3], 1],
        [[1, 2, 3, 4, 5, 6], 6],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['latencies', 'k'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='top_k_latency', title='Keep the k slowest requests', difficulty='medium',
                   summary='priority_queue, greater, heaps', params=['latencies', 'k'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 200})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto latencies = gym::as<std::vector<int>>(args[0]);
        auto k = gym::as<int>(args[1]);
        return gym::timed([&] { return solve(latencies, k); });
    });
}
```

### Editorial
`std::priority_queue` is a max-heap by default; `std::greater<int>` turns it into a min-heap, which is what "keep the largest k" needs: the smallest kept value is the one to evict. O(n log k) time and O(k) memory, versus O(n log n) and O(n) for sorting everything.

## Combine a list with a map
id: cpp_list
minutes: 9
summary: Move elements of a linked list without copying, and find them through a map of iterators.
concepts: std::list, splice, iterator stability, unordered_map of iterators, std::optional

**Goal:** build a structure that has both a fast lookup and a fast change of order. You need maps and iterators.

An editor shows the recently opened files, the latest first. Opening a file moves its name to the front. In a vector, that takes two slow steps: search for the name, then shift the names before it. With 50 000 entries and thousands of calls, you notice both. The trick is to use two containers, each for one of the steps.

### A list is a chain of nodes

`std::list` stores each element in its own **node**. A node knows the one before it and the one after it. To move an element, the list changes only these links. The element stays at its address.

| Operation | Effect | Cost |
|---|---|---|
| `l.push_front(x)`, `l.push_back(x)` | Adds an element at one end | O(1) |
| `l.front()`, `l.back()` | Reads the element at one end | O(1) |
| `l.erase(it)` | Removes the element at `it` | O(1) |
| `l.splice(pos, l, it)` | Moves the element at `it` in front of `pos` | O(1) |
| Find an element, reach the i-th one | Walks through the nodes | O(n) |

Since elements never move in memory, an iterator to one stays valid until you erase that element. This isn't true for a vector.

A list alone is rarely a good choice: walking through it is slow, because its nodes are spread over memory.

### Add a map that knows the positions

<figure>
<svg viewBox="0 0 560 170" width="560" role="img" aria-label="A map with the keys a.cc, b.cc and c.cc. Each entry points to a node of the list, whose order is c.cc, b.cc, a.cc." style="max-width:100%;height:auto">
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="180" y="42">a.cc</text><text x="320" y="42">b.cc</text><text x="460" y="42">c.cc</text>
<text x="180" y="142">c.cc</text><text x="320" y="142">b.cc</text><text x="460" y="142">a.cc</text>
</g>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<rect x="140" y="20" width="80" height="34"/><rect x="280" y="20" width="80" height="34"/><rect x="420" y="20" width="80" height="34"/>
<rect x="140" y="120" width="80" height="34"/><rect x="280" y="120" width="80" height="34"/><rect x="420" y="120" width="80" height="34"/>
<path d="M224 137H276M231 132l-7 5 7 5M269 132l7 5-7 5M364 137H416M371 132l-7 5 7 5M409 132l7 5-7 5"/>
<g stroke-dasharray="5 4"><path d="M190 54L444 116M320 54V116M450 54L196 116"/></g>
</g>
<g font-family="sans-serif" font-size="13" fill="currentColor" stroke="none">
<text x="20" y="42">Map</text><text x="20" y="142">List</text>
</g>
</svg>
<figcaption>The list keeps the order, the latest first. The map finds the node for a name.</figcaption>
</figure>

| Step | Uses | Cost |
|---|---|---|
| Is the name there, and where? | The map from name to list iterator | O(1) on average |
| Move it to the front | `splice` with that iterator | O(1) |

There is one rule, an invariant like those in chapter 6: **each node has exactly one entry in the map, and each entry points to its node.** So add to both, and remove from both.

### A result that may be missing

The next lab returns `std::optional<int>`: either an `int` or nothing.

| Expression | Meaning |
|---|---|
| `return 5;` | Return a value |
| `return std::nullopt;` | Return nothing |
| `if (result)` | Is there a value? |
| `*result` | The value. Only allowed if there is one. |

This is clearer than a special number such as -1, which might be a real value. Chapter 13 covers it in detail.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <list>
#include <optional>
#include <string>
#include <unordered_map>

class RecentFiles {
public:
    void open(const std::string& name) {
        auto found = where_.find(name);
        if (found != where_.end()) {
            names_.splice(names_.begin(), names_, found->second);
        } else {
            names_.push_front(name);
            where_[name] = names_.begin();
        }
    }

    // Removes the file that wasn't opened for the longest time and returns its name.
    std::optional<std::string> forget_oldest() {
        if (names_.empty()) return std::nullopt;
        std::string oldest = names_.back();      // a copy, before the node goes away
        where_.erase(oldest);
        names_.pop_back();
        return oldest;
    }

    const std::list<std::string>& names() const { return names_; }

private:
    std::list<std::string> names_;               // the latest first
    std::unordered_map<std::string, std::list<std::string>::iterator> where_;   // one entry per node
};

int main() {
    RecentFiles files;
    assert(!files.forget_oldest());              // nothing there

    for (const char* name : {"a.cc", "b.cc", "c.cc", "a.cc"}) files.open(name);
    assert((files.names() == std::list<std::string>{"a.cc", "c.cc", "b.cc"}));

    assert(files.forget_oldest() == "b.cc");
    files.open("b.cc");                          // comes back as a new entry
    for (const std::string& name : files.names()) std::cout << name << ' ';
    std::cout << '\n';
}
```

This program prints `b.cc a.cc c.cc`.

### Practice

1. Remove the line `where_.erase(oldest);` and build with AddressSanitizer. Opening `b.cc` again uses an iterator to a node that is gone: `heap-use-after-free`. Undo it.
2. Change `std::string oldest` to `const std::string& oldest`. Which line would then return a name that no longer exists? Undo it.
3. Add `bool close(const std::string& name)`. It removes one file and returns whether it was there.

**Further reading:** [`std::list::splice`](https://en.cppreference.com/w/cpp/container/list/splice), [`std::optional`](https://en.cppreference.com/w/cpp/utility/optional)

## Build an LRU cache
id: lru_cache
difficulty: medium
minutes: 30
concepts: std::list, unordered_map, iterators, splice

Implement `class LRU` for a cache of `capacity` entries (capacity ≥ 1):

- `std::optional<int> get(int key)`: the value, or `std::nullopt`. A hit makes the key the most recently used.
- `void put(int key, int value)`: insert or update; the key becomes most recently used. If the cache is over capacity, evict the least recently used key.
- `std::vector<int> keys() const`: keys from most to least recently used.

Every `get` and `put` must be O(1): the grader runs 300 000 operations on a cache of 50 000 entries.

### Hints
- Keep `std::list<std::pair<int, int>>` in recency order and `std::unordered_map<int, std::list<...>::iterator>` to find a node.
- `items_.splice(items_.begin(), items_, it)` moves a node to the front without invalidating any iterator.
- Evict `items_.back()`: erase its key from the map, then `pop_back()`.

### Starter
```cpp
#include <optional>
#include <vector>

class LRU {
public:
    explicit LRU(int capacity) {}
    std::optional<int> get(int key) { return std::nullopt; }
    void put(int key, int value) {}
    std::vector<int> keys() const { return {}; }
};
```

### Solution
```cpp
#include <list>
#include <optional>
#include <unordered_map>
#include <utility>
#include <vector>

class LRU {
public:
    explicit LRU(int capacity) : capacity_(capacity) {}

    std::optional<int> get(int key) {
        auto it = index_.find(key);
        if (it == index_.end()) return std::nullopt;
        items_.splice(items_.begin(), items_, it->second);
        return it->second->second;
    }

    void put(int key, int value) {
        if (auto it = index_.find(key); it != index_.end()) {
            it->second->second = value;
            items_.splice(items_.begin(), items_, it->second);
            return;
        }
        items_.emplace_front(key, value);
        index_[key] = items_.begin();
        if (static_cast<int>(items_.size()) > capacity_) {
            index_.erase(items_.back().first);
            items_.pop_back();
        }
    }

    std::vector<int> keys() const {
        std::vector<int> out;
        for (const auto& kv : items_) out.push_back(kv.first);
        return out;
    }

private:
    int capacity_;
    std::list<std::pair<int, int>> items_;
    std::unordered_map<int, std::list<std::pair<int, int>>::iterator> index_;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

from collections import OrderedDict


def reference(capacity, ops):
    cache, out = OrderedDict(), []
    for op in ops:
        if op[0] == "get":
            if op[1] in cache:
                cache.move_to_end(op[1])
                out.append(cache[op[1]])
            else:
                out.append(None)
        else:
            cache[op[1]] = op[2]
            cache.move_to_end(op[1])
            if len(cache) > capacity:
                cache.popitem(last=False)
    return [out, list(reversed(cache))]


def extra():
    return [{"capacity": 3, "ops": rand_ops(s, 300, 8)} for s in range(4)] + [
        {**big(7), "_name": "300k operations, capacity 50k"}]


def rand_ops(seed, n, keys):
    rng = random.Random(seed)
    return [["get", rng.randrange(keys)] if rng.random() < 0.5 else ["put", rng.randrange(keys), rng.randrange(100)]
            for _ in range(n)]

def big(seed=0):
    return {"capacity": 50_000, "ops": rand_ops(seed, 300_000, 120_000)}

CASES = [
        [2, [["put", 1, 10], ["put", 2, 20], ["get", 1], ["put", 3, 30], ["get", 2], ["get", 3]]],
        [1, [["put", 1, 1], ["put", 1, 2], ["get", 1], ["put", 2, 3], ["get", 1]]],
        [3, [["get", 5]]],
        [2, [["put", 1, 1], ["put", 2, 2], ["put", 1, 9], ["put", 3, 3], ["get", 2], ["get", 1]]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['capacity', 'ops'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='lru_cache', title='Build an LRU cache', difficulty='medium',
                   summary='std::list, unordered_map, iterators, splice', params=['capacity', 'ops'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 400})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<int>(args[0]);
        auto ops = gym::as<gym::Json>(args[1]);
        return gym::timed([&] { return [&] {
            LRU cache(capacity);
            std::vector<std::optional<int>> got;
            for (const gym::Json& op : ops.items) {
                auto name = gym::as<std::string>(op.items[0]);
                auto key = gym::as<int>(op.items[1]);
                if (name == "get") got.push_back(cache.get(key));
                else cache.put(key, gym::as<int>(op.items[2]));
            }
            return std::make_pair(got, cache.keys());
        }(); });
    });
}
```

### Editorial
The list holds the recency order and the map finds a node in O(1). `std::list` iterators stay valid when other nodes are inserted, erased or spliced, which is what makes storing them in the map safe; a `std::vector` or `std::deque` would invalidate them. `splice` relinks a node in O(1) without copying it. Updating an existing key must also move it to the front, the step most first attempts forget.

## Use your own type as a key
id: cpp_hashing
minutes: 9
summary: Write == and a hash function for a struct, and see how a weak hash makes a map slow.
concepts: hash function, operator==, collisions, hash combining, unordered_map

**Goal:** use a struct with several fields as the key of a hash table. You need `operator==` and `unordered_map`.

You count visits to the cells of a grid. The key is a row and a column together. `std::unordered_map<Cell, int>` doesn't compile, because the map doesn't know how to find a `Cell`. It needs two functions from you.

### How a hash table finds a key

A hash table is an array of **buckets**. A **hash function** turns the key into a number, and that number selects the bucket.

| Step | Uses |
|---|---|
| 1. Select the bucket | The hash of the key |
| 2. Compare the key with each entry in the bucket | `==` |

With about one entry in each bucket, this takes constant time. Two different keys with the same hash are a **collision**. The table still works, but both keys end up in the same bucket. If thousands of keys do, each lookup walks through thousands of entries.

| Property of the hash | Without it |
|---|---|
| Equal keys have equal hashes | Keys **aren't found**: the result is wrong |
| Different keys mostly have different hashes | Lookups are **slow** |

The first one means that the hash may use only fields that `==` compares.

### Mix the fields

For several fields, you have to make one number. The obvious ways collide a lot:

| Hash | Problem |
|---|---|
| `row ^ col` | (2, 3) and (3, 2) are the same, and (n, n) is always 0 |
| `row + col` | (1, 4), (2, 3) and (3, 2) are the same |
| `row` | All cells of a row are the same |

`^` is the exclusive or: it compares two numbers bit by bit and gives 1 where they differ. Don't expect help from `std::hash<int>`. In the common libraries, it returns the number itself.

A hash that works well puts the fields **side by side** in a 64-bit number and then **mixes** the bits:

```cpp
std::uint64_t h = (std::uint64_t{static_cast<std::uint32_t>(c.row)} << 32)
                | static_cast<std::uint32_t>(c.col);
h *= 0x9E3779B97F4A7C15u;
return h ^ (h >> 32);
```

| Line | Effect |
|---|---|
| `row << 32`, then <code>&#124;</code> with `col` | The row fills the upper 32 bits, the column the lower 32. No two cells are equal. |
| `h *= ...` | Multiplies by a large odd number. Each bit now influences all higher bits. |
| `h ^ (h >> 32)` | Brings the upper bits down, because the table mostly uses the lower ones |

If the fields need more than 64 bits, mix the first 64, add the next field with `^`, and multiply again.

### The complete program

```cpp
#include <cassert>
#include <cstdint>
#include <iostream>
#include <unordered_map>
#include <unordered_set>

struct Cell {
    int row, col;
    friend bool operator==(const Cell&, const Cell&) = default;
};

struct CellHash {
    std::size_t operator()(const Cell& c) const {
        std::uint64_t h = (std::uint64_t{static_cast<std::uint32_t>(c.row)} << 32)
                        | static_cast<std::uint32_t>(c.col);
        h *= 0x9E3779B97F4A7C15u;
        return h ^ (h >> 32);
    }
};

struct WeakHash {
    std::size_t operator()(const Cell& c) const {
        return static_cast<std::size_t>(c.row ^ c.col);
    }
};

int main() {
    std::unordered_map<Cell, int, CellHash> visits;     // the hash is the third argument
    ++visits[Cell{2, 3}];
    ++visits[Cell{3, 2}];
    ++visits[Cell{2, 3}];
    assert(visits.size() == 2);
    assert((visits.at(Cell{2, 3}) == 2));

    // How many different hashes do 10 000 cells get?
    std::unordered_set<std::size_t> good, weak;
    for (int row = 0; row < 100; ++row) {
        for (int col = 0; col < 100; ++col) {
            good.insert(CellHash{}(Cell{row, col}));
            weak.insert(WeakHash{}(Cell{row, col}));
        }
    }
    std::cout << good.size() << ' ' << weak.size() << '\n';
}
```

This program prints `10000 128`. With the weak hash, finding a cell takes about 40 comparisons on average instead of one or two.

`operator()` makes an object callable like a function. `CellHash{}` creates such an object, and `(Cell{row, col})` calls it.

### Practice

1. Leave out `, CellHash` in the declaration of `visits`. The compiler writes a long report. Find the line that mentions `Cell` and `hash`.
2. Use `WeakHash` for `visits`. All checks still pass: a weak hash costs time but doesn't change the result.
3. Add a field `int layer` to `Cell`, but only to the struct, not to `CellHash`. Is the map still correct? (Yes. Cells that differ only in the layer collide.) What if `==` ignored a field that the hash uses?

Programs that hash input from strangers need more: someone can choose keys that all collide. Use a hash with a secret key there, such as SipHash.

**Further reading:** [`std::hash`](https://en.cppreference.com/w/cpp/utility/hash), [Unordered associative containers](https://en.cppreference.com/w/cpp/named_req/UnorderedAssociativeContainer)

## Total traffic per network flow
id: flow_totals
difficulty: medium
minutes: 20
concepts: std::hash, unordered_map, operator==, hash combining

A network monitor adds up bytes per **flow**: the source and destination address and port, and the protocol. The structs are given. Write:

- `bool operator==(const Flow& a, const Flow& b)`: true when all five fields are equal.
- `struct FlowHash` with `std::size_t operator()(const Flow& f) const`.
- `std::vector<std::pair<Flow, long long>> flow_totals(const std::vector<Packet>& packets)`: one entry per flow with its total bytes, in order of first appearance.

Traffic from A to B and from B to A are two different flows.

The grader also hashes 200 000 flows that differ in only one or two fields: hosts talking to themselves, both directions of many conversations, port scans, and addresses in small consecutive ranges. At least 90% of the hashes must be different.

### Hints
- A map from `Flow` to the index of its entry in the result keeps the order of first appearance: `std::unordered_map<Flow, std::size_t, FlowHash>`.
- `try_emplace(flow, out.size())` returns an iterator and whether the flow was new.
- The five fields are 32 + 32 + 16 + 16 + 8 bits. Pack them into two 64-bit words and mix one after the other.

### Starter
```cpp
#include <cstddef>
#include <cstdint>
#include <utility>
#include <vector>

struct Flow {
    std::uint32_t src, dst;
    std::uint16_t src_port, dst_port;
    std::uint8_t protocol;
};
struct Packet {
    Flow flow;
    int bytes;
};

bool operator==(const Flow& a, const Flow& b) {
    return false;
}

struct FlowHash {
    std::size_t operator()(const Flow& f) const {
        return 0;
    }
};

std::vector<std::pair<Flow, long long>> flow_totals(const std::vector<Packet>& packets) {
    return {};
}
```

### Solution
```cpp
#include <cstddef>
#include <cstdint>
#include <unordered_map>
#include <utility>
#include <vector>

struct Flow {
    std::uint32_t src, dst;
    std::uint16_t src_port, dst_port;
    std::uint8_t protocol;
};
struct Packet {
    Flow flow;
    int bytes;
};

bool operator==(const Flow& a, const Flow& b) {
    return a.src == b.src && a.dst == b.dst && a.src_port == b.src_port && a.dst_port == b.dst_port &&
           a.protocol == b.protocol;
}

struct FlowHash {
    std::size_t operator()(const Flow& f) const {
        std::uint64_t addresses = std::uint64_t{f.src} << 32 | f.dst;
        std::uint64_t rest = std::uint64_t{f.src_port} << 24 | std::uint64_t{f.dst_port} << 8 | f.protocol;
        return static_cast<std::size_t>(mix(mix(addresses) ^ rest));
    }

private:
    static std::uint64_t mix(std::uint64_t h) {
        h *= 0x9E3779B97F4A7C15ull;
        return h ^ (h >> 32);
    }
};

std::vector<std::pair<Flow, long long>> flow_totals(const std::vector<Packet>& packets) {
    std::vector<std::pair<Flow, long long>> out;
    std::unordered_map<Flow, std::size_t, FlowHash> index;
    for (const Packet& p : packets) {
        auto [it, added] = index.try_emplace(p.flow, out.size());
        if (added) out.push_back({p.flow, 0});
        out[it->second].second += p.bytes;
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(packets, kind):
    if kind:
        return True
    totals = {}
    for *flow, size in packets:
        totals[tuple(flow)] = totals.get(tuple(flow), 0) + size
    return [[list(flow), size] for flow, size in totals.items()]


def random_packets(n, seed):
    rng = random.Random(seed)
    return [[rng.randrange(4), rng.randrange(4), rng.choice([80, 443]), rng.choice([80, 443]), rng.choice([6, 17]),
             rng.randrange(40, 1500)] for _ in range(n)]


CASES = [
    [[1, 2, 5000, 80, 6, 100], [2, 1, 80, 5000, 6, 40], [1, 2, 5000, 80, 6, 60]],
    [],
    [[9, 9, 7, 7, 17, 1]],
    [[1, 2, 3, 4, 6, 10], [1, 2, 3, 4, 17, 20], [1, 2, 4, 3, 6, 30], [2, 1, 3, 4, 6, 40], [1, 2, 3, 4, 6, 50]],
    [[4294967295, 0, 65535, 0, 255, 2000000000], [4294967295, 0, 65535, 0, 255, 2000000000]],
]


def cases():
    return ([{"packets": p, "kind": ""} for p in CASES] + [{"packets": random_packets(3000, 1), "kind": ""}]
            + [{"packets": [], "kind": k, "_name": f"hash quality: {k}"} for k in ("loopback", "both ways", "ports", "subnets")]
            + [{"packets": [], "kind": "equality", "_name": "flows that differ in one field"}])


def big(seed=0):
    rng = random.Random(seed)
    return {"packets": [[rng.randrange(1000), rng.randrange(1000), rng.randrange(1024, 1034), 443, 6, 100]
                        for _ in range(150_000)], "kind": ""}


def build():
    return Problem(slug="flow_totals", title="Total traffic per network flow", difficulty="medium",
                   summary="std::hash, unordered_map, operator==, hash combining", params=["packets", "kind"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <string>
#include "gym_io.hpp"
#include "solution.cpp"

std::vector<Flow> similar_flows(const std::string& kind) {
    std::vector<Flow> flows;
    for (std::uint32_t i = 0; i < 200'000; ++i) {
        auto low = static_cast<std::uint16_t>(i % 1000), high = static_cast<std::uint16_t>(i / 1000);
        if (kind == "loopback") flows.push_back({i, i, 443, 443, 6});
        else if (kind == "both ways") {
            std::uint32_t a = i / 2, b = a + 100'000;
            flows.push_back(i % 2 ? Flow{a, b, 5000, 80, 6} : Flow{b, a, 80, 5000, 6});
        } else if (kind == "ports") flows.push_back({10, 20, low, high, 17});
        else flows.push_back({0x0A000000u + low, 0x0A000000u + high, 443, 443, 6});
    }
    return flows;
}

int main() {
    return gym::serve([](const gym::Json& args) {
        std::vector<Packet> packets;
        for (const auto& p : gym::as<std::vector<std::vector<long long>>>(args[0])) {
            packets.push_back({{static_cast<std::uint32_t>(p[0]), static_cast<std::uint32_t>(p[1]),
                                static_cast<std::uint16_t>(p[2]), static_cast<std::uint16_t>(p[3]),
                                static_cast<std::uint8_t>(p[4])}, static_cast<int>(p[5])});
        }
        auto kind = gym::as<std::string>(args[1]);
        if (kind == "equality") {
            const Flow f{1, 2, 3, 4, 6};
            bool ok = f == Flow{1, 2, 3, 4, 6};
            for (const Flow& g : {Flow{9, 2, 3, 4, 6}, Flow{1, 9, 3, 4, 6}, Flow{1, 2, 9, 4, 6}, Flow{1, 2, 3, 9, 6}, Flow{1, 2, 3, 4, 9}})
                ok = ok && !(f == g);
            return gym::timed([&] { return ok; });
        }
        if (!kind.empty()) {
            auto flows = similar_flows(kind);
            return gym::timed([&]() -> gym::Raw {
                std::vector<std::size_t> hashes;
                for (const Flow& f : flows) hashes.push_back(FlowHash{}(f));
                std::sort(hashes.begin(), hashes.end());
                auto different = std::unique(hashes.begin(), hashes.end()) - hashes.begin();
                if (different >= 180'000) return gym::Raw{"true"};
                return gym::Raw{gym::dump("only " + std::to_string(different) + " different hashes for 200000 flows")};
            });
        }
        std::vector<std::pair<Flow, long long>> totals;
        auto result = gym::timed([&] { totals = flow_totals(packets); return 0; });
        std::vector<std::pair<std::vector<long long>, long long>> rows;
        for (const auto& [f, bytes] : totals) rows.push_back({{f.src, f.dst, f.src_port, f.dst_port, f.protocol}, bytes});
        result.json = gym::dump(rows);
        return result;
    });
}
```

### Editorial
The hash packs the fields into two words and mixes after each. Mixing matters because the map uses the hash modulo its bucket count, and `std::hash` of an integer is the integer itself in the common libraries. The four generated sets break the popular shortcuts:

- `h(src) ^ h(dst) ^ ...` gives every loopback flow the same hash and both directions of a conversation the same hash.
- `src + 31 * dst + ...` collides in small ranges: 1000 × 200 consecutive addresses produce only about 7 200 different sums.
- Leaving out the ports ("addresses are enough") puts a whole port scan in one bucket.
- The widely copied `h ^= v + 0x9e3779b9 + (h << 6) + (h >> 2)` mixes too little when the fields are small numbers: the port scan gives about 65 000 different hashes for 200 000 flows.

The map stores the position of each flow in `out`, so the output order doesn't depend on the unspecified order of `unordered_map`. The total is `long long`; two large packets already overflow `int` in the last fixed case. With C++20, `bool operator==(const Flow&) const = default;` inside the struct replaces the hand-written comparison.

## Change a container while you walk it
id: cpp_invalidation
minutes: 8
summary: Which operations leave iterators, pointers and references dangling, and three loops that stay correct.
concepts: iterator invalidation, erase, erase_if, vector growth, heap-use-after-free

**Goal:** add and remove elements in a loop without using a stale iterator. You need object lifetime from chapter 5.

A loop removes expired entries from a map. It works in every test. In production, it crashes once a week. The loop erased an entry and then asked the erased entry for the next one. The memory was free by then, but usually nobody had used it again yet.

An iterator, pointer or reference is **invalidated** when its element moves or is destroyed. Using it afterwards is undefined behavior. AddressSanitizer reports `heap-use-after-free`.

### What stays valid

| Container | After adding an element | After erasing an element |
|---|---|---|
| `vector`, `string` | Nothing if it had to grow. Otherwise, what lies before the new element. | What lies before the erased element |
| `deque` | References, if you add at either end. No iterators. | At either end, everything else. In the middle, nothing. |
| `unordered_map`, `unordered_set` | References and pointers. Iterators only if the table didn't grow. | Everything else |
| `map`, `set`, `list` | Everything | Everything else |

A vector grows when `size()` exceeds `capacity()`: it moves all elements to a new block. `v.reserve(n)` makes room for `n` elements, so that no move happens up to that size.

### Three loops that stay correct

**Remove while walking.** `erase` returns the iterator to the next element. Advance only if you didn't erase:

```cpp
for (auto it = m.begin(); it != m.end();) {
    if (expired(it->second)) it = m.erase(it);
    else ++it;
}
```

**Remove everything that matches.** `std::erase_if` from C++20 does the whole loop, for every container. In a vector, it is also much faster, because it moves each element at most once.

```cpp
std::erase_if(v, [](int x) { return x < 0; });
```

**Add while walking a vector.** Use an index, and read `size()` again in each round. An index stays correct when the elements move:

```cpp
for (std::size_t i = 0; i < todo.size(); ++i) {
    int task = todo[i];                      // a copy
    if (task > 0) todo.push_back(task - 1);
}
```

A range-based `for` hides an iterator. So `for (int x : v) v.push_back(x);` has the bug, even though you see no iterator.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <map>
#include <string>
#include <vector>

int main() {
    std::map<std::string, int> seconds_left{{"ana", 0}, {"bo", 30}, {"cy", 0}, {"di", 5}};
    for (auto it = seconds_left.begin(); it != seconds_left.end();) {
        if (it->second == 0) it = seconds_left.erase(it);
        else ++it;
    }
    assert(seconds_left.size() == 2);

    std::vector<int> samples{4, -1, 7, -3};
    std::erase_if(samples, [](int x) { return x < 0; });
    assert((samples == std::vector<int>{4, 7}));

    samples.reserve(10);
    int& first = samples[0];                 // taken after the vector has grown
    samples.push_back(9);                    // fits: 3 elements, room for at least 10
    first = 5;
    assert(samples[0] == 5);

    std::vector<int> todo{3};
    for (std::size_t i = 0; i < todo.size(); ++i) {
        int task = todo[i];
        if (task > 0) todo.push_back(task - 1);
    }
    for (int task : todo) std::cout << task << ' ';
    std::cout << '\n';
}
```

This program prints `3 2 1 0`.

### Practice

1. Take the reference `first` before `samples.reserve(10)` and build with AddressSanitizer. Read the report: where was the block freed, and where is it used? Undo it.
2. In the first loop, call `seconds_left.erase(it)` without storing the result, and always do `++it`. With GCC on Linux, AddressSanitizer may stay silent, because the step to the next entry runs inside the standard library, which was built without it. Build with `-D_GLIBCXX_DEBUG` as well: the library now checks its iterators and reports the error. Undo it.
3. Write the first loop as one call of `std::erase_if`. For a map, the lambda gets the whole entry: `[](const auto& entry) { return entry.second == 0; }`.

**Further reading:** [Iterator invalidation](https://en.cppreference.com/w/cpp/container#Iterator_invalidation), [`std::erase_if`](https://en.cppreference.com/w/cpp/container/vector/erase2)

## Fix the bug: expand a build target
id: fix_expand_jobs
difficulty: medium
minutes: 12
concepts: debugging, iterator invalidation, vector growth, breadth-first traversal

A build tool lists everything a target needs: the target itself, then what it needs directly, then what those need, and so on. Each job appears once, in the order it is discovered, together with the job that first asked for it (empty for the target). `needs` maps a job to the jobs it needs, in order; a job with no entry needs nothing. Jobs can need each other in a cycle.

`expand(needs, "app")` with `app → {ui, net}` and `ui → {net, log}` returns `{app, ""}, {ui, app}, {net, app}, {log, ui}`.

The function works when every job needs at most one other, and crashes or lists garbage on real projects. Find the defect in the report and fix it. Keep the order.

### Hints
- The report is a `heap-use-after-free`. Its second stack shows where the memory was freed. Which variable still points into it?
- `job` is a reference into `order`. What does `order.push_back` do to it, and when is `job` read next?

### Starter
```cpp
#include <cstddef>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Needs = std::unordered_map<std::string, std::vector<std::string>>;

struct Item {
    std::string job, needed_by;
};

std::vector<Item> expand(const Needs& needs, const std::string& target) {
    std::vector<Item> order{{target, ""}};
    std::unordered_set<std::string> seen{target};
    for (std::size_t i = 0; i < order.size(); ++i) {
        const std::string& job = order[i].job;
        auto it = needs.find(job);
        if (it == needs.end()) continue;
        for (const std::string& next : it->second) {
            if (seen.insert(next).second) order.push_back({next, job});
        }
    }
    return order;
}
```

### Solution
```cpp
#include <cstddef>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Needs = std::unordered_map<std::string, std::vector<std::string>>;

struct Item {
    std::string job, needed_by;
};

std::vector<Item> expand(const Needs& needs, const std::string& target) {
    std::vector<Item> order{{target, ""}};
    std::unordered_set<std::string> seen{target};
    for (std::size_t i = 0; i < order.size(); ++i) {     // order grows inside the loop
        const std::string job = order[i].job;            // a copy: push_back may move order's elements
        auto it = needs.find(job);
        if (it == needs.end()) continue;
        for (const std::string& next : it->second) {     // refers into needs, which doesn't change
            if (seen.insert(next).second) order.push_back({next, job});
        }
    }
    return order;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(needs, target):
    table, order, seen = dict((k, v) for k, v in needs), [[target, ""]], {target}
    for job, _ in order:
        for nxt in table.get(job, []):
            if nxt not in seen:
                seen.add(nxt)
                order.append([nxt, job])
    return order


def chain(n):
    return [[f"job{i}", [f"job{i + 1}"]] for i in range(n)]


CASES = [
    [[["app", ["ui", "net"]], ["ui", ["net", "log"]]], "app"],
    [[], "app"],
    [[["a", ["b"]], ["b", ["c", "a"]], ["c", ["a"]]], "a"],
    [[["x", ["y"]], ["other", ["z"]]], "other"],
    [[["a", ["a"]]], "a"],
    [chain(40), "job0"],
    [[["root", [f"lib-with-a-long-name-{i}" for i in range(50)]]] +
     [[f"lib-with-a-long-name-{i}", [f"header-{i % 7}", "core"]] for i in range(50)], "root"],
]


def cases():
    return [{"needs": n, "target": t} for n, t in CASES] + [
        {"needs": chain(50_000), "target": "job0", "_name": "a chain of 50 000 jobs"}]


def build():
    return Problem(slug="fix_expand_jobs", title="Fix the bug: expand a build target", difficulty="medium",
                   summary="debugging, iterator invalidation, vector growth, breadth-first traversal",
                   params=["needs", "target"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        Needs needs;
        for (auto& [job, list] : gym::as<std::vector<std::pair<std::string, std::vector<std::string>>>>(args[0])) needs[job] = list;
        auto target = gym::as<std::string>(args[1]);
        std::vector<Item> items;
        auto result = gym::timed([&] { items = expand(needs, target); return 0; });
        std::vector<std::pair<std::string, std::string>> rows;
        for (const Item& item : items) rows.push_back({item.job, item.needed_by});
        result.json = gym::dump(rows);
        return result;
    });
}
```

### Editorial
`job` refers to a string inside `order`. The first `order.push_back` in the inner loop may move all of `order` to a bigger block and free the old one; the second one then reads `job` from freed memory. That is why a job with a single need never fails: `job` isn't read again after the only push.

Copying the name is the fix. `order[i].job` written out in the `push_back` would work too, since it is looked up again each time and the new `Item` is built before the vector grows. The outer loop is already right: it goes by index and re-reads `order.size()`, where a range-based `for` would keep iterators into the old block. The inner loop is safe because `it->second` belongs to `needs`, which never changes.

`order.reserve(...)` would only hide the crash until a project outgrows the guess. The vector doubles as the breadth-first queue: everything before `i` is done, everything after it is waiting.

## Chapter 7 review
id: cpp_containers_review
minutes: 5
summary: How to get from the operations you need to the right container, or to two of them.
concepts: review, containers, choosing a data structure

**Goal:** choose containers from a description. The next lab doesn't tell you which ones to use.

### Choose by operation

| You need to | Use | Check |
|---|---|---|
| Keep things in order of arrival, reach the i-th one | `vector` | Do you search it inside a loop? |
| Add at one end and remove at the other | `deque` | |
| Know whether something is there | `unordered_set` | `insert` tells you if it is new |
| Find a value by its key | `unordered_map` | Does a question insert a key by accident? |
| Find the nearest key, or walk a range of keys | `map` | Did you check for `begin()` before `prev`? |
| Get the smallest or largest again and again | `priority_queue` | Is the right end on top? |
| Move elements without changing their address | `list`, with a map to find them | Are both updated together? |

### From a description to a design

1. **List the operations** and how often each one runs. Which of them happen inside a loop?
2. **Write the cost next to each one.** With 100 000 elements, O(n) for each of 100 000 operations is 10 000 000 000 steps. That is too slow.
3. **If no container is fast for all operations, use two.** One keeps the order, the other finds an element. Store in the second one what you need to reach the first: an index, a key or an iterator.
4. **Write down what connects them**, as an invariant. Then check every function that adds or removes.

### Four mistakes to look for

| Symptom | Likely cause |
|---|---|
| A map has entries nobody added | `m[key]` in a condition |
| Results differ between two machines | Output in the order of an `unordered_map` |
| It crashes now and then | A stale iterator or reference after `erase` or `push_back` |
| It is correct but slow for large inputs | A linear search inside a loop, or a weak hash |

## Take bookings for a room
id: room_bookings
difficulty: medium
minutes: 30
summary: Write a class that accepts, cancels and finds bookings that never overlap, quickly enough for 100 000 of them.
concepts: mixed practice

A meeting room can be booked by the minute. Write `class Room`:

- `bool book(long long id, int start, int end)` books the room from `start` up to, but not including, `end`. It returns `false` and changes nothing if the time overlaps a booking, if `id` already has a booking, or if `start >= end`.
- `bool cancel(long long id)` removes the booking `id`. It returns `false` if there is none.
- `std::optional<long long> who(int minute) const` returns the id of the booking at this minute, or `std::nullopt` if the room is free.

One booking may start in the minute in which another one ends. The id of a cancelled booking can be used again.

| Call | Returns | Reason |
|---|---|---|
| `book(1, 60, 90)` | `true` | |
| `book(2, 90, 120)` | `true` | Starts when 1 ends |
| `book(3, 80, 95)` | `false` | Overlaps 1 and 2 |
| `book(1, 200, 210)` | `false` | 1 already has a booking |
| `who(89)` | `1` | |
| `who(120)` | nothing | 2 has ended |
| `cancel(1)` | `true` | |
| `book(3, 80, 90)` | `true` | The time is free now |

The grader makes 200 000 calls with up to 100 000 bookings at the same time. Going through all bookings on each call is too slow.

### Hints
- Write down what each function has to find. `cancel` knows an id. `book` and `who` know a time.
- The bookings never overlap. So how many of them can contain a given minute, and which one do you have to look at?
- For `book`, only two bookings can be in the way: the last one that starts before `end`, or none. Think about why the earlier ones can't be.

### Starter
```cpp
#include <optional>

class Room {
public:
    bool book(long long id, int start, int end) { return false; }

    bool cancel(long long id) { return false; }

    std::optional<long long> who(int minute) const { return std::nullopt; }
};
```

### Solution
```cpp
#include <iterator>
#include <map>
#include <optional>
#include <unordered_map>

class Room {
public:
    bool book(long long id, int start, int end) {
        if (start >= end || start_of_.contains(id)) return false;
        auto after = bookings_.lower_bound(end);        // the first one that starts at or after end
        if (after != bookings_.begin() && std::prev(after)->second.end > start) return false;
        bookings_.emplace_hint(after, start, Booking{end, id});
        start_of_[id] = start;
        return true;
    }

    bool cancel(long long id) {
        auto found = start_of_.find(id);
        if (found == start_of_.end()) return false;
        bookings_.erase(found->second);
        start_of_.erase(found);
        return true;
    }

    std::optional<long long> who(int minute) const {
        auto after = bookings_.upper_bound(minute);     // the first one that starts later
        if (after == bookings_.begin()) return std::nullopt;
        const Booking& last = std::prev(after)->second;
        if (last.end <= minute) return std::nullopt;
        return last.id;
    }

private:
    struct Booking {
        int end;
        long long id;
    };

    std::map<int, Booking> bookings_;                   // by start; they never overlap
    std::unordered_map<long long, int> start_of_;       // for each booking, its key in bookings_
};
```

### Files
```python file=problem.py
import bisect
import random

from gymkit.spec import Problem

LOW, HIGH = -2**31, 2**31 - 1


def reference(calls):
    starts, bookings, start_of, out = [], {}, {}, []
    for name, *args in calls:
        if name == "book":
            who, start, end = args
            i = bisect.bisect_left(starts, end)
            ok = start < end and who not in start_of and (i == 0 or bookings[starts[i - 1]][0] <= start)
            if ok:
                starts.insert(i, start)
                bookings[start] = (end, who)
                start_of[who] = start
            out.append(int(ok))
        elif name == "cancel":
            start = start_of.pop(args[0], None)
            if start is not None:
                starts.pop(bisect.bisect_left(starts, start))
                del bookings[start]
            out.append(int(start is not None))
        else:
            i = bisect.bisect_right(starts, args[0])
            busy = i > 0 and bookings[starts[i - 1]][0] > args[0]
            out.append(bookings[starts[i - 1]][1] if busy else None)
    return out


CASES = [
    [["book", 1, 60, 90], ["book", 2, 90, 120], ["book", 3, 80, 95], ["book", 1, 200, 210], ["who", 89],
     ["who", 120], ["cancel", 1], ["book", 3, 80, 90], ["who", 60], ["who", 85]],
    [],
    [["who", 0], ["cancel", 7]],
    [["book", 1, 5, 5], ["book", 1, 6, 5], ["who", 5], ["book", 1, 5, 6], ["who", 5], ["who", 6], ["who", 4]],
    [["book", 1, 10, 20], ["book", 2, 0, 100], ["book", 3, 12, 15], ["book", 4, 10, 20], ["book", 5, 0, 11],
     ["book", 6, 19, 30], ["book", 7, 0, 10], ["book", 8, 20, 30], ["who", 10], ["who", 9], ["who", 20]],
    [["book", 5, 10, 20], ["cancel", 5], ["cancel", 5], ["who", 15], ["book", 5, 0, 15], ["who", 14], ["who", 15]],
    [["book", 0, 10, 20], ["who", 10], ["book", 0, 30, 40], ["cancel", 0], ["who", 10]],
    [["book", 2, 10, 20], ["book", 2, 12, 14], ["book", 3, 12, 14], ["cancel", 3], ["who", 13], ["cancel", 2], ["who", 13]],
    [["book", -1, LOW, 0], ["book", 9223372036854775807, 0, HIGH], ["who", LOW], ["who", -1], ["who", 0],
     ["who", HIGH - 1], ["who", HIGH], ["book", 4, LOW, HIGH]],
]


def mixed(rng, calls, ids, times, longest):
    out = []
    for _ in range(calls):
        kind = rng.random()
        if kind < 0.5:
            start = rng.randrange(times)
            out.append(["book", rng.randrange(ids), start, start + rng.randrange(0, longest)])
        elif kind < 0.7:
            out.append(["cancel", rng.randrange(ids)])
        else:
            out.append(["who", rng.randrange(-2, times + longest)])
    return out


def cases():
    rng = random.Random(7)
    return [{"calls": calls} for calls in CASES] + [
        {"calls": mixed(rng, 60, 12, 60, 15)} for _ in range(20)] + [
        {**big(1), "_name": "200 000 calls, up to 100 000 bookings"}]


def big(seed=0):
    rng = random.Random(seed)
    n = 100_000
    slots = list(range(n))
    rng.shuffle(slots)
    calls = [["book", i, slot * 10, slot * 10 + 10 - slot % 3] for i, slot in enumerate(slots)]
    for _ in range(25_000):
        i = rng.randrange(n)
        calls += [["who", rng.randrange(n * 10)], ["cancel", i],
                  ["book", i, slots[i] * 10, slots[i] * 10 + 5], ["who", slots[i] * 10 + 5]]
    return {"calls": calls}


def build():
    return Problem(slug='room_bookings', title='Take bookings for a room', difficulty='medium', summary='mixed practice',
                   params=['calls'], reference=reference, functional_cases=cases, performance_case=big,
                   time_limit_ms={"cpp": 400})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

struct Call {
    char kind;
    long long id;
    int start, end;
};

int main() {
    return gym::serve([](const gym::Json& args) {
        std::vector<Call> calls;
        for (const gym::Json& item : gym::as<gym::Json>(args[0]).items) {
            const auto& part = item.items;
            char kind = gym::as<std::string>(part[0])[0];
            if (kind == 'b') calls.push_back({kind, gym::as<long long>(part[1]), gym::as<int>(part[2]), gym::as<int>(part[3])});
            else if (kind == 'c') calls.push_back({kind, gym::as<long long>(part[1]), 0, 0});
            else calls.push_back({kind, 0, gym::as<int>(part[1]), 0});
        }
        return gym::timed([&] {
            Room room;
            const Room& view = room;
            std::vector<std::optional<long long>> out;
            for (const Call& c : calls) {
                if (c.kind == 'b') out.push_back(room.book(c.id, c.start, c.end));
                else if (c.kind == 'c') out.push_back(room.cancel(c.id));
                else out.push_back(view.who(c.start));
            }
            return out;
        });
    });
}
```

### Editorial
`book` and `who` search by time, and `cancel` searches by id. No single container is fast for both, so there are two: a `std::map` from the start to the booking, and an `std::unordered_map` from the id to the start. Each booking is in both. That is why `cancel` erases from both, and `book` changes neither before all checks have passed.

The bookings never overlap, so the order of their starts is also the order of their ends. This is what makes a single check enough. Of all bookings that start before `end`, the last one also ends last. If it ends at or before `start`, all the others do, too. Bookings that start at or after `end` can't overlap. This also covers a new booking that encloses an existing one, which is easy to miss if you only check whether `start` or `end` lies inside another booking.

`who` works in the same way: only the last booking that starts at or before the minute can contain it. It needs `upper_bound`, because a booking that starts exactly at this minute counts. `book` needs `lower_bound`, because a booking that starts exactly at `end` doesn't.

`book`, `who` and `cancel` take O(log n). A sorted vector finds the place just as quickly, but each insertion shifts the elements behind it. `emplace_hint` tells the map where the new entry belongs, which saves a second search. `bookings_[start] = ...` works as well.

# 8 · Algorithms, iterators and lambdas
Prefer a named algorithm to a raw loop, and know what it costs.

## Use named algorithms
id: cpp_algorithms
minutes: 9
summary: Find, count, add up and sort with the standard library, and read the ranges and results it uses.
concepts: algorithm, numeric, iterators, half-open ranges, accumulate, find, sort

**Goal:** replace common loops with a call that says what it does. You need vectors and iterators.

Here is a loop from a monitoring program:

```cpp
bool found = false;
for (std::size_t i = 0; i < codes.size(); ++i) {
    if (codes[i] == 500) { found = true; break; }
}
```

A reader has to check the start, the end, the condition and the `break` before they know what it does. `std::find(codes.begin(), codes.end(), 500)` says it in one word, and it has been tested by everyone who uses the library.

### An algorithm works on a range

You pass two iterators: the first element and the position **after** the last one. This is the half-open range `[first, last)` that you know from pointers. So the same function works for a vector, an array, a string or only a part of them.

<figure>
<svg viewBox="0 0 560 130" width="560" role="img" aria-label="Five boxes with 200, 404, 500, 200, 503. begin() points to the first box. find for 500 points to the third box. end() points behind the last box." style="max-width:100%;height:auto">
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="75" y="40">200</text><text x="155" y="40">404</text><text x="235" y="40">500</text><text x="315" y="40">200</text><text x="395" y="40">503</text>
<text x="75" y="105">begin()</text><text x="235" y="105">find(…, 500)</text><text x="475" y="105">end()</text>
</g>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<path d="M35 18H435V52H35ZM115 18V52M195 18V52M275 18V52M355 18V52"/>
<path d="M435 18H515V52H435" stroke-dasharray="4 4"/>
<path d="M75 86V58M70 65l5-7 5 7M235 86V58M230 65l5-7 5 7M475 86V58M470 65l5-7 5 7"/>
</g>
</svg>
<figcaption>A search returns a position. If nothing matches, it returns the end of the range.</figcaption>
</figure>

### The ones you need most

In this table, `f, l` stands for `v.begin(), v.end()`.

| Call | Result |
|---|---|
| `std::find(f, l, x)` | The position of the first `x`, or `l` |
| `std::count(f, l, x)` | How many elements equal `x` |
| `std::max_element(f, l)` | The position of the largest, or `l` if the range is empty |
| `std::accumulate(f, l, 0LL)` | The sum, starting from the third argument |
| `std::sort(f, l)` | Nothing. It sorts the range, smallest first. |
| `std::reverse(f, l)` | Nothing. It reverses the range. |
| `std::transform(f, l, out, fn)` | Writes `fn(x)` for each `x`, starting at `out` |

`std::accumulate` is in `<numeric>`, the others are in `<algorithm>`. Sorting takes O(n log n), and the others take O(n).

### Two rules

| Rule | If you forget it |
|---|---|
| Compare a returned position with the end before you use it | `*v.end()` is undefined behavior |
| The third argument of `accumulate` decides the type of the sum | `0` adds up in `int` and can overflow. `0LL` uses `long long`. |

To get an index from a position, subtract `v.begin()`.

C++20 adds versions that take the whole container, such as `std::ranges::sort(v)`. Chapter 14 covers them.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    std::vector<int> codes{200, 404, 500, 200, 503};
    auto it = std::find(codes.begin(), codes.end(), 500);
    assert(it != codes.end());
    assert(it - codes.begin() == 2);                 // its index
    assert(std::find(codes.begin(), codes.end(), 301) == codes.end());
    assert(std::count(codes.begin(), codes.end(), 200) == 2);

    std::vector<int> bytes{2'000'000'000, 1'500'000'000};
    long long total = std::accumulate(bytes.begin(), bytes.end(), 0LL);
    assert(total == 3'500'000'000);

    std::vector<int> ms{40, 10, 90, 20};
    assert(*std::max_element(ms.begin(), ms.end()) == 90);
    std::sort(ms.begin() + 1, ms.end());             // only a part
    assert((ms == std::vector<int>{40, 10, 20, 90}));
    std::sort(ms.begin(), ms.end());
    std::reverse(ms.begin(), ms.end());              // largest first
    for (int x : ms) std::cout << x << ' ';
    std::cout << '\n';
}
```

This program prints `90 40 20 10`.

### Practice

1. Change `0LL` to `0` and build with `-fsanitize=undefined`. The sum overflows, and the check fails. Undo it.
2. Find the index of the slowest entry in `ms` with `std::max_element`, before the vector is sorted.
3. Print the second occurrence of 200 in `codes`. Start the second `find` one position after the first result.

**Further reading:** [Algorithms library](https://en.cppreference.com/w/cpp/algorithm), [`std::accumulate`](https://en.cppreference.com/w/cpp/algorithm/accumulate)

## Pass a function with a lambda
id: cpp_lambdas
minutes: 9
summary: Write a small function where you need it, and choose whether it copies or refers to the variables around it.
concepts: lambda, capture by value, capture by reference, generic lambda, predicate

**Goal:** give an algorithm your own condition, and keep a function for later. You need the algorithms from the previous lesson.

`std::find` looks for one value. But you want the first reading above a limit, and the limit is only known when the program runs. So you have to pass a condition instead of a value. A **lambda** is a function without a name that you write right where you need it:

```cpp
auto it = std::find_if(v.begin(), v.end(), [limit](int x) { return x > limit; });
```

| Part | Meaning |
|---|---|
| `[limit]` | The **capture**: variables from outside that the function may use |
| `(int x)` | The parameters. The algorithm passes each element. |
| `{ return x > limit; }` | The body |

A function that answers yes or no is called a **predicate**. Many algorithms have a version for one, and most of their names end in `_if`:

| Call | Result |
|---|---|
| `std::find_if(f, l, pred)` | The position of the first match, or `l` |
| `std::count_if(f, l, pred)` | How many elements match |
| `std::any_of`, `std::all_of`, `std::none_of` | `true` if any, all or none match |

### Copy or refer?

| Capture | The lambda gets | Use it when |
|---|---|---|
| `[limit]` | A copy, made when the lambda is created | It runs later, or it only reads a small value |
| `[&limit]` | A reference to the variable | It runs right away and changes the variable or reads a large object |
| `[cut = limit + 2]` | A new variable with this value | You need a computed value |
| `[&]` | A reference to everything it uses | Short lambdas that run right away |

The difference shows when the variable changes, or when it is gone. **A lambda that you return or store must not refer to local variables.** They end with the function, and the reference dangles, just as a returned pointer to a local variable does.

### Keep a lambda

Each lambda has its own type without a name, so you store it with `auto`. You call it like a function: `too_slow(7)`.

With `auto` as the parameter type, one lambda works for several types: `[](auto x) { return x > 5; }` accepts an `int` as well as a `double`. This is a **generic lambda**.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>

// Returns a function that adds a fixed tax to a price.
auto make_pricer(int tax) {
    return [tax](int price) { return price + tax; };   // a copy: tax ends with make_pricer
}

int main() {
    std::vector<int> ms{12, 48, 7, 95, 51};

    int limit = 50;
    auto too_slow = [limit](int x) { return x > limit; };
    assert(*std::find_if(ms.begin(), ms.end(), too_slow) == 95);
    assert(std::count_if(ms.begin(), ms.end(), too_slow) == 2);

    limit = 10;                                        // the copy in too_slow stays 50
    assert(!too_slow(48));

    int calls = 0;
    auto counting = [&calls](int x) { ++calls; return x > 0; };
    assert(std::all_of(ms.begin(), ms.end(), counting));
    assert(calls == 5);                                // the lambda changed our variable

    auto add_tax = make_pricer(19);
    assert(add_tax(100) == 119);

    auto twice = [](auto x) { return x + x; };         // works for int and double
    std::cout << twice(21) << ' ' << twice(1.25) << '\n';
}
```

This program prints `42 2.5`.

### Practice

1. Change `[limit]` to `[&limit]`. Which check fails, and why? (`too_slow(48)`: the lambda now sees the new limit, 10.) Undo it.
2. Change `[tax]` to `[&tax]` and build with `-Wall -fsanitize=address`. What do the compiler or the sanitizer report? Undo it.
3. Count the values between two limits `low` and `high` with one lambda that captures both.

**Further reading:** [Lambda expressions](https://en.cppreference.com/w/cpp/language/lambda), [Avoid capturing by reference when the lambda is used non-locally](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rf-value-capture)

## Build a threshold callback
id: make_alarm
difficulty: easy
minutes: 15
concepts: C++14, generic lambdas, init-capture

Return a generic lambda from `make_alarm` that reports whether a reading is strictly greater than `baseline + 2`. Capture the computed threshold by value. The grader passes integer and fractional inputs to the callback after `make_alarm` returns, so capturing a local threshold by reference would leave a dangling reference.

For baseline 3, readings `[5, 5.5, 6]` produce two alarms. The grader returns the total alarm count. Inputs stay within ±1000. Use C++14 syntax.

### Hints
- Initialize a capture inside the square brackets.
- An `int` parameter would truncate 5.5. Use `auto`.

### Starter
```cpp
auto make_alarm(int baseline) {
    return [](auto x) { return false; };
}
```

### Solution
```cpp
auto make_alarm(int baseline) {
    return [cut = baseline + 2](auto x) { return x > cut; };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    base, ints, fractions = xs
    return sum(x > base + 2 for x in ints + fractions)

def cases():
    return [{"xs": xs} for xs in [
        [3, [5, 6], [5.5]], [-3, [-2, -1, 0], [-1.1, -0.9]], [4, [], []],
        [0, [2, 2], [2.01]], [8, [11, 12], [9.75]], [-5, [], [-3.7]],
    ]]

def build():
    return Problem(slug="make_alarm", title="Build a threshold callback", difficulty="easy",
                   summary="C++14, generic lambdas, init-capture", params=["xs"], reference=reference, functional_cases=cases)
```

```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto xs = gym::as<std::tuple<int, std::vector<int>, std::vector<double>>>(args[0]);
        return gym::timed([&] {
            auto alarm = make_alarm(std::get<0>(xs));
            int n = 0;
            for (int x : std::get<1>(xs)) n += alarm(x);
            for (double x : std::get<2>(xs)) n += alarm(x);
            return n;
        });
    });
}
```

### Editorial
The closure owns the adjusted limit. Each call compares its argument without first truncating it to an integer. Construction and a single call each use constant time and space.

```cpp
auto make_alarm(int baseline) {
    return [cut = baseline + 2](auto x) { return x > cut; };
}
```

## Search in sorted data
id: cpp_binary_search
minutes: 8
summary: Find a position in a sorted vector in O(log n), and count the elements in a range of values.
concepts: lower_bound, upper_bound, binary search, sorted vector

**Goal:** answer many questions about the same sorted data. You need `lower_bound` from the lesson on sorted maps.

You have a million timestamps and want to know how many events happened between 9:00 and 9:05, then between 9:05 and 9:10, and so on. `std::count_if` reads all million values for each question. If the values are sorted, you only have to find two positions.

### Halve the range

**Binary search** looks at the middle element. If the value you want can't be in the left half, it continues in the right half, and the other way round. Each step halves what is left, so 20 steps are enough for a million elements.

<figure>
<svg viewBox="0 0 560 150" width="560" role="img" aria-label="The sorted values 10, 20, 20, 20, 35, 50 with the indexes 0 to 5. lower_bound(20) points to index 1. upper_bound(20) points to index 4." style="max-width:100%;height:auto">
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="70" y="80">10</text><text x="150" y="80">20</text><text x="230" y="80">20</text><text x="310" y="80">20</text><text x="390" y="80">35</text><text x="470" y="80">50</text>
<g font-size="12"><text x="70" y="112">0</text><text x="150" y="112">1</text><text x="230" y="112">2</text><text x="310" y="112">3</text><text x="390" y="112">4</text><text x="470" y="112">5</text></g>
<text x="150" y="22">lower_bound(20)</text><text x="390" y="22">upper_bound(20)</text>
</g>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<path d="M30 58H510V92H30ZM110 58V92M190 58V92M270 58V92M350 58V92M430 58V92"/>
<path d="M150 30V54M145 47l5 7 5-7M390 30V54M385 47l5 7 5-7"/>
</g>
</svg>
<figcaption>The first element that is at least 20, and the first that is more than 20.</figcaption>
</figure>

| Call | Result |
|---|---|
| `std::lower_bound(f, l, x)` | The first position with an element `>= x`, or `l` |
| `std::upper_bound(f, l, x)` | The first position with an element `> x`, or `l` |
| `std::binary_search(f, l, x)` | `true` if `x` is there, but not where |

### Count with two positions

| Question | Answer |
|---|---|
| How many are equal to `x`? | `upper_bound(x) - lower_bound(x)` |
| How many are in `[a, b)`? | `lower_bound(b) - lower_bound(a)` |
| How many are smaller than `x`? | `lower_bound(x) - begin` |

### What it needs

The range must be **sorted by the same order** that the search uses. If it isn't, you get a meaningless position and no error. For a vector that is sorted from largest to smallest, pass the order as the last argument: `std::greater<int>()`. `lower_bound` then finds the first element that is `<= x`.

Sorting costs O(n log n) once. For a single question, a simple loop is cheaper. For many questions about the same data, sorting pays off. If values are added between the questions, use a `std::map` or `std::set`.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <vector>

// How many values are in [from, to)? The vector is sorted.
long long count_between(const std::vector<int>& sorted, int from, int to) {
    auto first = std::lower_bound(sorted.begin(), sorted.end(), from);
    auto last = std::lower_bound(sorted.begin(), sorted.end(), to);
    return last - first;
}

int main() {
    std::vector<int> times{10, 20, 20, 20, 35, 50};
    assert(count_between(times, 15, 40) == 4);
    assert(count_between(times, 20, 35) == 3);       // 35 is not included
    assert(count_between(times, 60, 90) == 0);

    auto first = std::lower_bound(times.begin(), times.end(), 20);
    auto after = std::upper_bound(times.begin(), times.end(), 20);
    assert(first - times.begin() == 1);
    assert(after - first == 3);                      // three times 20
    assert(std::lower_bound(times.begin(), times.end(), 99) == times.end());

    std::vector<int> falling{50, 35, 20, 10};
    auto it = std::lower_bound(falling.begin(), falling.end(), 30, std::greater<int>());
    std::cout << *it << '\n';                        // the first that is at most 30
}
```

This program prints `20`.

### Practice

1. In `count_between`, use `upper_bound` for `last`. Which check fails? (The second one: 35 is now included.) Undo it.
2. Leave out `std::greater<int>()`. The result is now `end()`, and `*it` is undefined behavior. Undo it.
3. Write `bool contains(const std::vector<int>& sorted, int x)` with `lower_bound`. Which two checks does it need?

**Further reading:** [`std::lower_bound`](https://en.cppreference.com/w/cpp/algorithm/lower_bound)

## Fill a latency histogram
id: latency_buckets
difficulty: easy
minutes: 12
concepts: lower_bound, binary search, std::vector

A metrics library counts request latencies into buckets, Prometheus-style. `bounds` is strictly increasing. Sample `x` goes into the first bucket `i` with `x <= bounds[i]`; samples above the last bound go into one extra overflow bucket. Return the `bounds.size() + 1` counts.

`bounds = {10, 50, 100}`, `samples = {3, 10, 11, 75, 500, 50}` gives `{2, 2, 1, 1}`.

The grader sends a million samples and 100 000 bounds.

### Hints
- `std::lower_bound(bounds.begin(), bounds.end(), x)` returns the first bound `>= x`, or `end()` for the overflow bucket. Subtract `bounds.begin()` for the index.

### Starter
```cpp
#include <vector>

std::vector<long long> solve(const std::vector<int>& bounds, const std::vector<int>& samples) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <vector>

std::vector<long long> solve(const std::vector<int>& bounds, const std::vector<int>& samples) {
    std::vector<long long> counts(bounds.size() + 1, 0);
    for (int x : samples) {
        auto it = std::lower_bound(bounds.begin(), bounds.end(), x);
        ++counts[it - bounds.begin()];
    }
    return counts;
}
```

### Files
```python file=problem.py
import bisect
import random

from gymkit.spec import Problem

def reference(bounds, samples):
    counts = [0] * (len(bounds) + 1)
    for x in samples:
        counts[bisect.bisect_left(bounds, x)] += 1
    return counts


def big():
    rng = random.Random(2)
    bounds = sorted(rng.sample(range(1, 10_000_000), 100_000))
    return {"bounds": bounds, "samples": [rng.randrange(0, 10_500_000) for _ in range(1_000_000)]}


def extra():
    rng = random.Random(9)
    out = []
    for _ in range(4):
        b = sorted(rng.sample(range(-20, 200), rng.randrange(1, 8)))
        out.append({"bounds": b, "samples": [rng.randrange(-30, 220) for _ in range(50)]})
    return out + [{**big(), "_name": "1M samples, 100k buckets"}]

CASES = [
        [[10, 50, 100], [3, 10, 11, 75, 500, 50]],
        [[10, 50, 100], []],
        [[], [1, 2, 3]],
        [[0], [-1, 0, 1]],
        [[-2147483648, 2147483647], [-2147483648, 0, 2147483647]],
]


def cases():
    return [dict(zip(['bounds', 'samples'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='latency_buckets', title='Fill a latency histogram', difficulty='easy',
                   summary='lower_bound, binary search, std::vector', params=['bounds', 'samples'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto bounds = gym::as<std::vector<int>>(args[0]);
        auto samples = gym::as<std::vector<int>>(args[1]);
        return gym::timed([&] { return solve(bounds, samples); });
    });
}
```

### Editorial
A scan over the bounds per sample is O(n·m): 10¹¹ comparisons for the big case. Binary search makes it O(n log m), about 17 comparisons per sample. `lower_bound` matches the "`x <= bound`" rule exactly; `upper_bound` would put a sample equal to a bound into the next bucket. Real histogram libraries go further for a fixed bucket layout (linear or exponential bounds) and compute the index with arithmetic or a `log2`, with no search at all.

## Add up any range quickly
id: cpp_prefix_sums
minutes: 9
summary: Compute running totals once, then get the sum of any range with one subtraction.
concepts: prefix sums, difference arrays, half-open ranges, overflow

**Goal:** answer many questions about sums of ranges. You need half-open ranges and `long long`.

A report shows how many bytes a customer used between any two days. Adding up the days for each question takes O(n). With a million days and a million questions, that is up to 10¹² additions.

### Keep the running total

Store the total **before** each day. This array is called the **prefix sums**:

| Index | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| `bytes` | 5 | 1 | 4 | 2 | |
| `before` | 0 | 5 | 6 | 10 | 12 |

`before[i]` is the sum of the first `i` values. The sum of days 1 and 2, the range `[1, 3)`, is everything before day 3 minus everything before day 1:

```text
before[3] - before[1] = 10 - 5 = 5
```

| Detail | Reason |
|---|---|
| `before` has one element more than the data | `before[n]` is the total of everything |
| `before[0]` is 0 | A range that starts at 0 needs no special case |
| The range is `[from, to)` | An empty range gives 0 without a check |
| The type fits the **total** | A few values of 10⁹ already overflow `int` |

After one pass in O(n), each answer takes O(1). This works for anything that you can add and subtract, for example the number of errors: add 1 for an error and 0 otherwise.

### The reverse: change whole ranges

Sometimes you have many changes and one question at the end: "add 5 to all days in `[2, 7)`", a million times, then print the days. Store only where the value **changes**:

| Step | Code |
|---|---|
| Add `v` from `from` on | `change[from] += v;` |
| Stop adding at `to` | `change[to] -= v;` |
| At the end, compute the values | A running total over `change` |

This is a **difference array**. It needs one element more than the data, because `to` can be `n`.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <vector>

std::vector<long long> totals_before(const std::vector<int>& values) {
    std::vector<long long> before(values.size() + 1, 0);
    for (std::size_t i = 0; i < values.size(); ++i) {
        before[i + 1] = before[i] + values[i];
    }
    return before;
}

int main() {
    std::vector<long long> before = totals_before({5, 1, 4, 2});
    assert(before[3] - before[1] == 5);
    assert(before[4] - before[0] == 12);         // everything
    assert(before[2] - before[2] == 0);          // empty

    // Three days. Add 10 on days 0 and 1, then 5 on days 1 and 2.
    std::vector<long long> change(3 + 1, 0);
    change[0] += 10;
    change[2] -= 10;
    change[1] += 5;
    change[3] -= 5;

    long long now = 0;
    for (std::size_t day = 0; day < 3; ++day) {
        now += change[day];
        std::cout << now << ' ';
    }
    std::cout << '\n';
}
```

This program prints `10 15 5`.

The library has `std::partial_sum`, but it adds in the type of the **input**. For a `std::vector<int>`, it can overflow even if the output is `long long`. The loop above is safe, because `before[i]` is a `long long`.

### Practice

1. Make `before` a `std::vector<int>` and pass three values of 1,000,000,000. Build with `-fsanitize=undefined` and read the report. Undo it.
2. Write a function that counts the codes from 500 up in a range `[from, to)` of a list of status codes, in O(1) per question.
3. When would prefix sums be the wrong choice? (When values change between the questions: each change affects all later totals. Chapter 9 has a structure for that.)

**Further reading:** [`std::partial_sum`](https://en.cppreference.com/w/cpp/algorithm/partial_sum), [`std::inclusive_scan`](https://en.cppreference.com/w/cpp/algorithm/inclusive_scan)

## Answer range-sum queries
id: range_totals
difficulty: medium
minutes: 14
concepts: partial_sum, prefix sums, long long, std::vector

A billing dashboard shows how many bytes a customer transferred between two days. `bytes[i]` is day `i`'s total (up to 10⁹). Each query `{l, r}` asks for the sum over days `l` to `r - 1` (half-open, `0 ≤ l ≤ r ≤ n`). Return one sum per query.

`bytes = {5, 1, 4, 2}` with queries `{0, 4}`, `{1, 3}`, `{2, 2}` gives `{12, 5, 0}`.

The grader sends 10⁶ days and 10⁶ queries.

### Hints
- Build `prefix` of size `n + 1` with `prefix[0] = 0` and `prefix[i + 1] = prefix[i] + bytes[i]`; then a query is `prefix[r] - prefix[l]`.
- The sums need `long long`. `std::partial_sum` keeps its running total in the **input** element type (`int` here), so either write the loop yourself or use `std::inclusive_scan(first, last, out, std::plus<>(), 0LL)`, which accumulates in the type of its initial value.

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<long long> solve(const std::vector<int>& bytes, const std::vector<std::pair<int, int>>& queries) {
    return {};
}
```

### Solution
```cpp
#include <utility>
#include <vector>

std::vector<long long> solve(const std::vector<int>& bytes, const std::vector<std::pair<int, int>>& queries) {
    std::vector<long long> prefix(bytes.size() + 1, 0);
    for (std::size_t i = 0; i < bytes.size(); ++i) prefix[i + 1] = prefix[i] + bytes[i];
    std::vector<long long> out;
    out.reserve(queries.size());
    for (auto [l, r] : queries) out.push_back(prefix[r] - prefix[l]);
    return out;
}
```

### Files
```python file=problem.py
import itertools
import random

from gymkit.spec import Problem

def reference(bytes, queries):
    prefix = [0, *itertools.accumulate(bytes)]
    return [prefix[r] - prefix[l] for l, r in queries]


def rand_case(seed, n, q, top):
    rng = random.Random(seed)
    qs = []
    for _ in range(q):
        a, b = rng.randrange(n + 1), rng.randrange(n + 1)
        qs.append([min(a, b), max(a, b)])
    return {"bytes": [rng.randrange(top + 1) for _ in range(n)], "queries": qs}


def big():
    return rand_case(8, 1_000_000, 1_000_000, 1_000_000_000)


def extra():
    return [rand_case(s, 20, 30, 100) for s in range(3)] + [rand_case(5, 50, 10, 1_000_000_000)] + [
        {**rand_case(8, 200_000, 100_000, 1_000_000_000), "_name": "200k days, 100k queries"}]

CASES = [
        [[5, 1, 4, 2], [[0, 4], [1, 3], [2, 2]]],
        [[], [[0, 0]]],
        [[1000000000, 1000000000, 1000000000], [[0, 3], [3, 3], [0, 1]]],
]


def cases():
    return [dict(zip(['bytes', 'queries'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='range_totals', title='Answer range-sum queries', difficulty='medium',
                   summary='partial_sum, prefix sums, long long, std::vector', params=['bytes', 'queries'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto bytes = gym::as<std::vector<int>>(args[0]);
        auto queries = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        return gym::timed([&] { return solve(bytes, queries); });
    });
}
```

### Editorial
Summing each range directly is O(n) per query, up to 10¹² additions for the big case. One pass of prefix sums makes every query O(1). Two details: the extra leading zero makes `l = 0` and empty ranges need no special case, and the type of the accumulator matters. `std::partial_sum` keeps its running total in the input's element type, so over a `vector<int>` three days of 10⁹ bytes overflow `int` before they are stored in the `long long` vector, even with `std::plus<long long>()`. `std::inclusive_scan` with an initial value `0LL` accumulates in `long long`; a plain loop says the same thing explicitly.

## Remove many elements at once
id: cpp_erase
minutes: 7
summary: Why erasing in a loop is slow, and what remove_if really does.
concepts: remove_if, erase, erase_if, quadratic time

**Goal:** remove all matching elements from a large vector. You need `erase` and lambdas.

A server keeps its sessions in a vector and removes the expired ones every minute. A loop with `v.erase(it)` is correct, but each call moves all later elements one place to the left. With a million sessions, half of them expired, that is about 250 billion moves. The server stands still for a minute or more.

### One pass is enough

`std::remove_if` walks through the vector once and moves each element that **stays** to the front:

| Step | Elements |
|---|---|
| Before | 5, −1, 7, −3, 9 |
| After `remove_if` for negative numbers | 5, 7, 9, *?*, *?* |
| After `erase` from the returned position | 5, 7, 9 |

The name is misleading: `remove_if` **removes nothing**. An algorithm only has iterators, and with those it can't change the size of the vector. It returns the position after the last element that stays. What follows is left over, and you have to cut it off:

```cpp
auto kept_end = std::remove_if(v.begin(), v.end(), is_negative);
v.erase(kept_end, v.end());
```

You will often see both in one line. This is the **erase-remove idiom**.

### Which one to use

| You have | Write |
|---|---|
| C++20 | `std::erase_if(v, pred)`, or `std::erase(v, x)` for one value. Both return the number of removed elements. |
| Older code, or only a part of a vector | `remove_if`, then `erase` |
| A `map` or `set` | `std::erase_if`. `remove_if` doesn't work, because keys can't be moved. |
| One element, and the order doesn't matter | Swap it with the last one, then `pop_back()`: O(1) |

The first three keep the order of the elements that stay, and they take O(n) for a vector.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::vector<int> readings{5, -1, 7, -3, 9};
    auto kept_end = std::remove_if(readings.begin(), readings.end(), [](int x) { return x < 0; });
    assert(kept_end - readings.begin() == 3);
    assert(readings.size() == 5);                    // nothing is gone yet
    readings.erase(kept_end, readings.end());
    assert((readings == std::vector<int>{5, 7, 9}));

    std::vector<std::string> files{"a.tmp", "b.txt", "c.tmp"};
    auto removed = std::erase_if(files, [](const std::string& f) { return f.ends_with(".tmp"); });
    assert(removed == 2);
    assert(files.size() == 1);

    std::vector<int> ids{10, 20, 30, 40};
    std::swap(ids[1], ids.back());                   // the order changes
    ids.pop_back();
    for (int id : ids) std::cout << id << ' ';
    std::cout << '\n';
}
```

This program prints `10 40 30`.

### Practice

1. Leave out the line with `readings.erase`. The next check fails, because the vector still has 5 elements. Print them. Undo it.
2. Write `readings.erase(kept_end)` without the second argument. It removes one element instead of all that are left over. Undo it.
3. Remove all empty strings from a `std::vector<std::string>` with one call of `std::erase`.

**Further reading:** [`std::remove`](https://en.cppreference.com/w/cpp/algorithm/remove), [`std::erase_if`](https://en.cppreference.com/w/cpp/container/vector/erase2)

## Erase expired sessions in place
id: erase_expired
difficulty: easy
minutes: 12
concepts: erase-remove, remove_if, lambdas

A session table is a `std::vector` of `(session_id, expires_at)` pairs. Remove every session with `expires_at <= now`, keeping the others in their order, in place. The grader reads the vector back. There can be 1 000 000 sessions, so erasing one element at a time (O(n²)) is too slow.

`[(1, 50), (2, 10), (3, 70)]` with `now = 50` becomes `[(3, 70)]`.

### Hints
- `std::remove_if` moves the kept elements to the front and returns the new logical end; it doesn't shrink the vector.
- C++20: `std::erase_if(v, pred)` does both steps.

### Starter
```cpp
#include <utility>
#include <vector>

void solve(std::vector<std::pair<long long, long long>>& sessions, long long now) {
}
```

### Solution
```cpp
#include <algorithm>
#include <utility>
#include <vector>

void solve(std::vector<std::pair<long long, long long>>& sessions, long long now) {
    sessions.erase(std::remove_if(sessions.begin(), sessions.end(),
                                  [now](const auto& s) { return s.second <= now; }),
                   sessions.end());
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(sessions, now):
    return [s for s in sessions if s[1] > now]

def big(seed=0, n=1_000_000):
    rng = random.Random(seed)
    return {"sessions": [[i, rng.randrange(1000)] for i in range(n)], "now": 500}


def extra():
    return [{**big(7, 300_000), "_name": "300k sessions, half expired"}]

CASES = [
        [[[1, 50], [2, 10], [3, 70]], 50],
        [[], 5],
        [[[1, 1], [2, 2]], 100],
        [[[1, 9], [2, 8]], 0],
        [[[5, 3], [6, 2], [7, 3], [8, 1]], 2],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['sessions', 'now'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='erase_expired', title='Erase expired sessions in place', difficulty='easy',
                   summary='erase-remove, remove_if, lambdas', params=['sessions', 'now'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 150})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto sessions = gym::as<std::vector<std::pair<long long, long long>>>(args[0]);
        auto now = gym::as<long long>(args[1]);
        return gym::timed([&] { return [&] { solve(sessions, now); return sessions; }(); });
    });
}
```

### Editorial
Erase-remove is one pass: `remove_if` compacts the survivors with moves and `erase` drops the tail. Calling `erase(it)` inside a loop shifts every later element each time, O(n²), and invalidates the iterator you are holding unless you use its return value.

## Sort, then walk through once
id: cpp_sweep
minutes: 9
summary: Solve questions about overlapping time ranges by sorting them and keeping a little state.
concepts: sorting pairs, sweep, intervals, events

**Goal:** answer questions about intervals without comparing each one with all others. You need `std::sort` and pairs.

You have the start and end of each phone call and want to know how many lines were busy at the same time. Comparing each call with every other one takes O(n²). For 100 000 calls, that is 10 billion comparisons. If you go through the calls **in order of time**, one pass is enough, because you only have to remember what is going on right now.

### Turn intervals into events

Each call becomes two events: a line becomes busy, and later it becomes free. Here are the calls `[1, 4)`, `[3, 6)` and `[6, 9)`:

| Time | Event | Busy lines |
|---|---|---|
| 1 | +1 | 1 |
| 3 | +1 | **2** |
| 4 | −1 | 1 |
| 6 | −1 | 0 |
| 6 | +1 | 1 |
| 9 | −1 | 0 |

At time 6, one call ends and another one starts. They don't overlap, so the end has to come first. If each event is a pair of time and change, `std::sort` does this by itself: it compares the first parts and, if they are equal, the second parts. And −1 is smaller than +1.

### Or sort the intervals

For other questions, sort the intervals by their start and remember the latest end so far. The next interval has a start that is at least as large as all earlier ones, so two cases are left:

| Compare the next start with the latest end | Meaning |
|---|---|
| `start > latest_end` | There is a gap |
| `start <= latest_end` | It overlaps or touches what came before |

Then update: `latest_end = std::max(latest_end, end)`. The `max` is important, because a long interval can contain a short one.

### The pattern

| Question | Sort | Remember |
|---|---|---|
| How many at the same time? | Events by time | The current number and the highest one |
| How long was nothing going on? | Intervals by start | The latest end |
| Which ones belong together? | Intervals by start | The current group |

Sorting takes O(n log n), and the pass takes O(n).

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <utility>
#include <vector>

using Interval = std::pair<int, int>;                // [first, second)

int most_at_once(const std::vector<Interval>& calls) {
    std::vector<std::pair<int, int>> events;         // time, change
    for (const auto& [start, end] : calls) {
        events.push_back({start, +1});
        events.push_back({end, -1});
    }
    std::sort(events.begin(), events.end());
    int busy = 0, most = 0;
    for (const auto& [time, change] : events) {
        busy += change;
        most = std::max(most, busy);
    }
    return most;
}

// The time without any call between the first start and the last end.
int quiet_time(std::vector<Interval> calls) {        // a copy, because we sort it
    if (calls.empty()) return 0;
    std::sort(calls.begin(), calls.end());
    int quiet = 0, latest_end = calls[0].second;
    for (const auto& [start, end] : calls) {
        if (start > latest_end) quiet += start - latest_end;
        latest_end = std::max(latest_end, end);
    }
    return quiet;
}

int main() {
    assert(most_at_once({{3, 6}, {6, 9}, {1, 4}}) == 2);
    assert(most_at_once({{1, 5}, {5, 9}}) == 1);     // one ends as the other starts
    assert(quiet_time({{8, 9}, {1, 4}}) == 4);
    assert(quiet_time({{1, 10}, {2, 3}, {12, 13}}) == 2);   // [2, 3) lies inside [1, 10)
    std::cout << most_at_once({{0, 9}, {1, 2}, {1, 3}, {4, 5}}) << '\n';
}
```

This program prints `3`.

`using Interval = std::pair<int, int>;` gives a type a second, shorter name.

### Practice

1. In `quiet_time`, replace the `std::max` with `latest_end = end;`. Which check fails? (The one with `[2, 3)` inside `[1, 10)`.) Undo it.
2. Suppose the end belongs to the call, so `[1, 5]` and `[5, 9]` do overlap. How do you have to sort the events?
3. Change `most_at_once` so that it also returns the time at which the highest number was reached first.

**Further reading:** [`std::sort`](https://en.cppreference.com/w/cpp/algorithm/sort), [Comparing pairs](https://en.cppreference.com/w/cpp/utility/pair/operator_cmp)

## Merge maintenance windows
id: merge_intervals
difficulty: medium
minutes: 20
concepts: sort, vector, sweep

Maintenance windows are half-open intervals `[start, end)` in seconds, unsorted, possibly overlapping. Merge every pair that overlaps **or touches** (`[1, 3)` and `[3, 5)` become `[1, 5)`) and return the result sorted by start. Every interval has `start < end`.

`[(5, 8), (1, 3), (2, 4)]` gives `[(1, 4), (5, 8)]`.

### Hints
- Sort by start (`std::sort` on pairs compares `first`, then `second`).
- Extend the last merged window while the next start is `<=` its end, taking the larger end.

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<std::pair<long long, long long>> solve(std::vector<std::pair<long long, long long>> windows) {
    return windows;
}
```

### Solution
```cpp
#include <algorithm>
#include <utility>
#include <vector>

std::vector<std::pair<long long, long long>> solve(std::vector<std::pair<long long, long long>> windows) {
    std::sort(windows.begin(), windows.end());
    std::vector<std::pair<long long, long long>> out;
    for (const auto& [start, end] : windows) {
        if (!out.empty() && start <= out.back().second) {
            out.back().second = std::max(out.back().second, end);
        } else {
            out.emplace_back(start, end);
        }
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(windows):
    out = []
    for s, e in sorted(windows):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out

def big(seed=0, n=500_000):
    rng = random.Random(seed)
    w = []
    for _ in range(n):
        s = rng.randrange(10**9)
        w.append([s, s + rng.randrange(1, 3000)])
    return {"windows": w}


def extra():
    return [{**big(7, 350_000), "_name": "350k windows"}]

CASES = [
        [[[5, 8], [1, 3], [2, 4]]],
        [[]],
        [[[1, 3], [3, 5]]],
        [[[1, 10], [2, 3], [4, 5]]],
        [[[-5, -1], [0, 2]]],
        [[[4, 6], [1, 2], [2, 3], [6, 7]]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['windows'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='merge_intervals', title='Merge maintenance windows', difficulty='medium',
                   summary='sort, vector, sweep', params=['windows'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 300})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto windows = gym::as<std::vector<std::pair<long long, long long>>>(args[0]);
        return gym::timed([&] { return solve(windows); });
    });
}
```

### Editorial
Taking the parameter by value gives the function its own copy to sort. Once sorted, an interval can only overlap the last merged one. `std::max` on the end handles a window nested inside another. O(n log n).

## Sort by several rules
id: cpp_comparators
minutes: 8
summary: Write a comparator for several fields, and keep the original order of equal elements.
concepts: comparator, strict weak ordering, stable_sort, projections

**Goal:** sort records in different ways for different purposes. You need lambdas and the rules for an order from chapter 6.

A task list can be sorted by priority, by deadline or by name, depending on which column the user clicks. An `operator<` in the class allows only one order. So you pass the order to `std::sort` as a function, the **comparator**. It answers one question: must `a` come before `b`?

### One field after the other

```cpp
[](const Task& a, const Task& b) {
    if (a.priority != b.priority) return a.priority > b.priority;   // high first
    return a.deadline < b.deadline;                                 // then early first
}
```

Each field gets one line: if the values differ, this field decides. The last field needs no `if`. To reverse a field, use `>` instead of `<`.

For two equal elements, a comparator must return `false`. So use `<` or `>`, but never `<=` or `>=`. If you break this rule, `std::sort` may read outside the vector.

### What happens to equal elements?

| Function | Elements that the comparator calls equal |
|---|---|
| `std::sort` | Any order |
| `std::stable_sort` | Keep the order they had before |

"Ties keep their original order" means `std::stable_sort`. Stability also lets you sort in two steps: first by name, then stable by priority. Within each priority, the names are still in order.

### A shorter way for one field

`std::ranges::sort` can sort by a member without a lambda. The third argument is a **projection**: what to compare of each element.

```cpp
std::ranges::sort(tasks, {}, &Task::name);                    // by name
std::ranges::sort(tasks, std::greater{}, &Task::priority);    // by priority, high first
```

`{}` stands for the usual order, smallest first. `&Task::name` names the member.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <string>
#include <vector>

struct Task {
    std::string name;
    int priority;
    int deadline;
};

std::string names(const std::vector<Task>& tasks) {
    std::string out;
    for (const Task& t : tasks) out += t.name + " ";
    return out;
}

int main() {
    std::vector<Task> tasks{{"deploy", 2, 30}, {"backup", 1, 10}, {"alert", 2, 10}, {"archive", 1, 10}};

    std::stable_sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) {
        if (a.priority != b.priority) return a.priority > b.priority;
        return a.deadline < b.deadline;
    });
    assert(names(tasks) == "alert deploy backup archive ");   // backup was before archive

    std::ranges::sort(tasks, {}, &Task::name);
    assert(names(tasks) == "alert archive backup deploy ");

    std::ranges::stable_sort(tasks, std::greater{}, &Task::priority);
    std::cout << names(tasks) << '\n';                        // by priority, then by name
}
```

This program prints `alert deploy archive backup`.

### Practice

1. Change the comparator so that a task with an earlier deadline comes first and the priority decides between equal deadlines.
2. What is wrong with `return a.priority > b.priority || a.deadline < b.deadline;`? Find two tasks that would each have to come before the other.
3. Replace `std::ranges::stable_sort` with `std::ranges::sort`. Here, the output may stay the same, but only by luck: nothing promises the order of the names any more.

**Further reading:** [`std::stable_sort`](https://en.cppreference.com/w/cpp/algorithm/stable_sort), [Compare requirements](https://en.cppreference.com/w/cpp/named_req/Compare)

## Rank a leaderboard
id: rank_by
difficulty: medium
minutes: 15
concepts: stable_sort, comparators, tuples

Rows are `(name, score, seconds)`. Rank by score descending, then by time ascending. Rows equal on both keep their input order. Return the names in rank order.

`[("ann", 90, 30), ("bo", 95, 50), ("cy", 90, 20), ("di", 90, 30)]` gives `["bo", "cy", "ann", "di"]`.

### Hints
- `std::stable_sort` keeps equal elements in their original order; `std::sort` doesn't promise that.
- Compare with `std::tie(b.score, a.seconds) < std::tie(a.score, b.seconds)`, or write the two comparisons out.

### Starter
```cpp
#include <string>
#include <tuple>
#include <vector>

std::vector<std::string> solve(std::vector<std::tuple<std::string, int, int>> rows) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <string>
#include <tuple>
#include <vector>

std::vector<std::string> solve(std::vector<std::tuple<std::string, int, int>> rows) {
    std::stable_sort(rows.begin(), rows.end(), [](const auto& a, const auto& b) {
        return std::tie(std::get<1>(b), std::get<2>(a)) < std::tie(std::get<1>(a), std::get<2>(b));
    });
    std::vector<std::string> names;
    for (const auto& row : rows) names.push_back(std::get<0>(row));
    return names;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(rows):
    return [r[0] for r in sorted(rows, key=lambda r: (-r[1], r[2]))]


def extra():
    rng = random.Random(3)
    rows = [[f"p{i}", rng.randrange(3), rng.randrange(2)] for i in range(2000)]
    return [{"rows": rows, "_name": "2000 rows with many ties"}]

CASES = [
        [[["ann", 90, 30], ["bo", 95, 50], ["cy", 90, 20], ["di", 90, 30]]],
        [[]],
        [[["a", 1, 1], ["b", 1, 1], ["c", 1, 1]]],
        [[["x", -5, 0], ["y", 0, 9]]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['rows'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='rank_by', title='Rank a leaderboard', difficulty='medium',
                   summary='stable_sort, comparators, tuples', params=['rows'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto rows = gym::as<std::vector<std::tuple<std::string, int, int>>>(args[0]);
        return gym::timed([&] { return solve(rows); });
    });
}
```

### Editorial
`std::tie` builds tuples of references that compare lexicographically, so one expression states both keys; swapping `a` and `b` for the score makes it descending. Introsort, which `std::sort` uses, is not stable, and with many ties it reorders them: the 2000-row case catches that.

## Find a median without sorting
id: cpp_selection
minutes: 7
summary: Get the element at one position of the sorted order in O(n), or only the first k in order.
concepts: nth_element, partial_sort, median, percentiles

**Goal:** find a median or a percentile in a large vector. You need `std::sort` and iterators.

A dashboard shows the median response time of two million requests. The median is the value in the middle of the sorted data. Sorting puts all two million values in order, but you only need one of them.

### Put one element in its place

`std::nth_element(first, nth, last)` arranges the range so that the element at `nth` is the one that would be there after sorting. Everything before it is at most as large, and everything after it is at least as large. Neither side is sorted.

| | Elements, with position 3 in bold |
|---|---|
| Before | 40, 10, 90, 20, 70, 30, 60 |
| After `nth_element` for position 3, for example | 10, 20, 30, **40**, 60, 70, 90 |
| Equally possible | 30, 10, 20, **40**, 90, 60, 70 |

### Choose by what you need

| You need | Use | Cost |
|---|---|---|
| One position, such as the median | `std::nth_element(f, f + k, l)` | O(n) on average |
| The first `k` in order | `std::partial_sort(f, f + k, l)` | O(n log k) |
| Everything in order, or many positions | `std::sort(f, l)` | O(n log n) |

All three change the vector. Pass a copy if the caller still needs the original order. The position must exist, so check for an empty vector first.

### From percent to position

The **nearest-rank** percentile `p` of `n` values is the value with the rank `p · n / 100`, rounded up. Two details cause most errors:

| Detail | Do this |
|---|---|
| Ranks start at 1, positions at 0 | Use the position `rank - 1` |
| Rounding up with `double` can be off by one | Use whole numbers: `(p * n + 99) / 100` |

For 7 values and `p = 50`, the rank is `(350 + 99) / 100 = 4`, so the position is 3.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <vector>

// The nearest-rank percentile. values must not be empty, and 1 <= p <= 100.
int percentile(std::vector<int> values, long long p) {      // a copy
    long long n = static_cast<long long>(values.size());
    long long rank = (p * n + 99) / 100;
    auto nth = values.begin() + (rank - 1);
    std::nth_element(values.begin(), nth, values.end());
    return *nth;
}

int main() {
    std::vector<int> ms{40, 10, 90, 20, 70, 30, 60};
    assert(percentile(ms, 50) == 40);
    assert(percentile(ms, 100) == 90);
    assert(percentile(ms, 1) == 10);
    assert(percentile({5}, 99) == 5);

    std::partial_sort(ms.begin(), ms.begin() + 3, ms.end(), std::greater<int>());
    std::cout << ms[0] << ' ' << ms[1] << ' ' << ms[2] << '\n';   // the three slowest
}
```

This program prints `90 70 60`.

### Practice

1. Remove the `- 1` in `percentile`. The first check fails. For `p = 100`, it is worse: the position is the end of the vector, where there is no element. Undo it.
2. After `nth_element` for position `k`, how do you find the smallest element **after** it without sorting? (With `std::min_element` from `k + 1` to the end.)
3. Compute the median of an even number of values as the average of the two in the middle.

**Further reading:** [`std::nth_element`](https://en.cppreference.com/w/cpp/algorithm/nth_element), [`std::partial_sort`](https://en.cppreference.com/w/cpp/algorithm/partial_sort)

## Compute p50, p90 and p99
id: p99
difficulty: medium
minutes: 18
concepts: nth_element, percentiles

Return the nearest-rank percentiles p50, p90 and p99 of `ms`: the value at 1-based rank `ceil(p·n/100)` in sorted order. `ms` is non-empty and can hold 2 000 000 samples, so the grader's time limit rules out three full sorts but not one `nth_element` per percentile.

`[15, 20, 35, 40, 50]` gives `[35, 50, 50]`.

### Hints
- The rank in integers: `(p * n + 99) / 100`. Floats give `ceil(0.07 * 100) == 8`.
- `std::nth_element(v.begin(), v.begin() + r - 1, v.end())` puts the right element at index `r - 1` in O(n) average time.
- Compute the largest percentile first? It doesn't matter for correctness, but each call partially orders the vector.

### Starter
```cpp
#include <vector>

std::vector<int> solve(std::vector<int> ms) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <vector>

std::vector<int> solve(std::vector<int> ms) {
    long long n = static_cast<long long>(ms.size());
    std::vector<int> out;
    for (long long p : {50, 90, 99}) {
        long long rank = (p * n + 99) / 100;
        std::nth_element(ms.begin(), ms.begin() + (rank - 1), ms.end());
        out.push_back(ms[rank - 1]);
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(ms):
    s = sorted(ms)
    return [s[(p * len(s) + 99) // 100 - 1] for p in (50, 90, 99)]

def big(seed=0):
    rng = random.Random(seed)
    return {"ms": [rng.randrange(10**6) for _ in range(2_000_000)]}

CASES = [
        [[15, 20, 35, 40, 50]],
        [[7]],
        [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]],
        [[5, 5, 5, 1]],
        [[3, 1, 2]],
        [[200, 199, 198, 197, 196, 195, 194, 193, 192, 191, 190, 189, 188, 187, 186, 185, 184, 183, 182, 181, 180, 179, 178, 177, 176, 175, 174, 173, 172, 171, 170, 169, 168, 167, 166, 165, 164, 163, 162, 161, 160, 159, 158, 157, 156, 155, 154, 153, 152, 151, 150, 149, 148, 147, 146, 145, 144, 143, 142, 141, 140, 139, 138, 137, 136, 135, 134, 133, 132, 131, 130, 129, 128, 127, 126, 125, 124, 123, 122, 121, 120, 119, 118, 117, 116, 115, 114, 113, 112, 111, 110, 109, 108, 107, 106, 105, 104, 103, 102, 101, 100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90, 89, 88, 87, 86, 85, 84, 83, 82, 81, 80, 79, 78, 77, 76, 75, 74, 73, 72, 71, 70, 69, 68, 67, 66, 65, 64, 63, 62, 61, 60, 59, 58, 57, 56, 55, 54, 53, 52, 51, 50, 49, 48, 47, 46, 45, 44, 43, 42, 41, 40, 39, 38, 37, 36, 35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['ms'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='p99', title='Compute p50, p90 and p99', difficulty='medium',
                   summary='nth_element, percentiles', params=['ms'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 150})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto ms = gym::as<std::vector<int>>(args[0]);
        return gym::timed([&] { return solve(ms); });
    });
}
```

### Editorial
`nth_element` partitions around the requested position: everything before it is not larger, everything after not smaller. That is all a percentile needs, in O(n) average time. The integer rank formula avoids the floating-point error in `ceil(p / 100.0 * n)`.

## Chapter 8 review
id: cpp_algorithms_review
minutes: 5
summary: Which algorithm fits which question, and when it pays to prepare the data first.
concepts: review, algorithms, preprocessing

**Goal:** see which steps a task needs before you write code. The next lab combines several of them.

### From the question to the tool

| Question | Tool | Check |
|---|---|---|
| Is it there? How many? | `find_if`, `count_if` | Did you compare the result with the end? |
| Where in sorted data? How many between two values? | `lower_bound`, `upper_bound` | Is it sorted by the same order? |
| The sum of a range, many times | Prefix sums | Does the type fit the total? |
| What overlaps? How many at once? | Sort, then one pass | What happens at equal times? |
| In which order? | `sort` with a comparator | Does it return `false` for equal elements? Do ties matter? |
| The median, a percentile | `nth_element` | Is the position in the range? |
| Without the matching ones | `erase_if` | Is there an `erase` in a loop? |

### Prepare once, answer often

With `n` elements and `q` questions, compare the total work:

| Approach | Work | For `n = q = 200,000` |
|---|---|---|
| Read all data for each question | `n · q` | 40,000,000,000 steps |
| Sort once, then search | `n log n + q log n` | About 7,000,000 steps |

Preparing pays off if the data stays the same between the questions. Ask yourself what you would like to have when a question arrives: sorted data, running totals, a map from key to position? Then build exactly that.

### Before you hand it in

1. Try an empty input and a single element.
2. Try equal values, and questions exactly at a boundary.
3. Think about the largest possible sum.
4. Check every lambda that outlives its function: does it capture by value?

## Report the balance between two dates
id: account_report
difficulty: medium
minutes: 22
summary: Answer 200 000 questions about 200 000 unsorted payments.
concepts: mixed practice

A bank exports the payments of an account as `(time, cents)` pairs, **in no particular order**. The time is in seconds. Money that leaves the account has a negative amount. Several payments can have the same time.

Each question is a pair `(from, to)` and asks about the payments with `from <= time < to`. Return one pair for each question, in the order of the questions:

- how many payments there are, and
- the sum of their amounts in cents.

If `to <= from`, there are none, and the answer is `(0, 0)`.

With the payments `(50, 1000)`, `(10, 500)`, `(50, -300)` and `(90, 200)`:

| Question | Payments | Answer |
|---|---|---|
| `(10, 50)` | 500 | `(1, 500)` |
| `(50, 91)` | 1000, −300, 200 | `(3, 900)` |
| `(11, 50)` | none | `(0, 0)` |
| `(90, 10)` | none | `(0, 0)` |

There can be 200 000 payments and 200 000 questions, with amounts of up to 10¹² cents. Reading all payments for each question is too slow.

### Hints
- The payments stay the same while you answer. What could you prepare once, so that each question takes only a few steps?
- If the payments were in order of time, where would the ones for a question be?
- You then know the first position and the position after the last. How do you get the sum between them without a loop?

### Starter
```cpp
#include <utility>
#include <vector>

using Pair = std::pair<long long, long long>;

std::vector<Pair> solve(const std::vector<Pair>& payments, const std::vector<Pair>& questions) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <utility>
#include <vector>

using Pair = std::pair<long long, long long>;

std::vector<Pair> solve(const std::vector<Pair>& payments, const std::vector<Pair>& questions) {
    std::vector<Pair> sorted = payments;
    std::sort(sorted.begin(), sorted.end());

    std::vector<long long> times;
    std::vector<long long> before{0};                    // before[i]: sum of the first i amounts
    for (const auto& [time, cents] : sorted) {
        times.push_back(time);
        before.push_back(before.back() + cents);
    }

    auto position = [&](long long time) {                // of the first payment at or after time
        return std::lower_bound(times.begin(), times.end(), time) - times.begin();
    };

    std::vector<Pair> out;
    for (const auto& [from, to] : questions) {
        if (to <= from) {
            out.push_back({0, 0});
            continue;
        }
        auto first = position(from), last = position(to);
        out.push_back({last - first, before[last] - before[first]});
    }
    return out;
}
```

### Files
```python file=problem.py
import bisect
import random

from gymkit.spec import Problem

BIG = 10**12


def reference(payments, questions):
    ordered = sorted(map(tuple, payments))
    times, before = [t for t, _ in ordered], [0]
    for _, cents in ordered:
        before.append(before[-1] + cents)
    out = []
    for start, end in questions:
        a, b = bisect.bisect_left(times, start), bisect.bisect_left(times, end)
        out.append([b - a, before[b] - before[a]] if start < end else [0, 0])
    return out


CASES = [
    [[[50, 1000], [10, 500], [50, -300], [90, 200]], [[10, 50], [50, 91], [11, 50], [90, 10], [50, 50], [0, 100]]],
    [[], [[0, 10], [10, 0]]],
    [[[5, 7]], []],
    [[[5, 7]], [[5, 6], [4, 5], [6, 9], [5, 5], [-5, 100]]],
    [[[3, 1], [3, 2], [3, 4], [2, 8], [4, 16]], [[3, 4], [2, 3], [2, 4], [4, 5], [3, 5]]],
    [[[-10, BIG], [-20, BIG], [0, -BIG]], [[-20, 0], [-20, 1], [-15, 1], [-10, -10]]],
    [[[i, 2_000_000_000] for i in range(9, -1, -1)], [[0, 10], [2, 8]]],
]


def generated(rng, n, q, span, cents):
    return {"payments": [[rng.randrange(span), rng.randint(-cents, cents)] for _ in range(n)],
            "questions": [[rng.randrange(-2, span + 2), rng.randrange(-2, span + 2)] for _ in range(q)]}


def big(seed=0, size=200_000):
    return generated(random.Random(seed), size, size, 10**9, BIG)


def cases():
    rng = random.Random(5)
    return [{"payments": p, "questions": q} for p, q in CASES] + [
        generated(rng, rng.randrange(1, 30), 30, 25, 100) for _ in range(15)] + [
        {**big(1, 150_000), "_name": "150 000 payments, 150 000 questions"}]


def build():
    return Problem(slug='account_report', title='Report the balance between two dates', difficulty='medium',
                   summary='mixed practice', params=['payments', 'questions'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 400})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto payments = gym::as<std::vector<std::pair<long long, long long>>>(args[0]);
        auto questions = gym::as<std::vector<std::pair<long long, long long>>>(args[1]);
        return gym::timed([&] { return solve(payments, questions); });
    });
}
```

### Editorial
The payments don't change, so preparing them once pays off. Sorting by time puts the payments of every question next to each other. Two binary searches find where they start and end, and prefix sums give the sum between these two positions with one subtraction. The total is O((n + q) log n).

Both searches use `lower_bound`. For `from`, it finds the first payment at or after it, which belongs to the answer. For `to`, it finds the first one that no longer does. Payments with the same time need no special treatment, because their order doesn't change the sum.

Without the check for `to <= from`, the last position could lie before the first, and both results would be wrong: a negative number of payments and a sum with the wrong sign.

The lambda `position` captures `times` by reference. That is safe here, because it only runs inside `solve`. A map from time to amount would lose payments, since several can have the same time.

A map from time to running total, with one entry for each time, also finds the sums. For data that never changes, two sorted vectors use less memory and are faster to search.

# 9 · Data structures: graphs, union-find and Fenwick trees
Represent graphs, group items while links arrive, and keep sums that change, each in O(log n) or better.

## Find the shortest path in a network
id: cpp_graphs
minutes: 10
summary: Store connections as adjacency lists, and find the fewest steps with breadth-first search.
concepts: graphs, adjacency lists, BFS, std::queue

**Goal:** find out how many steps lie between two points of a network. You need vectors of vectors and half-open ranges.

A message has to get from one machine to another. Not every machine is connected to every other one, so it may have to pass through several. What is the smallest number of cables on the path? The same question appears for flights with a change, friends of friends and moves in a game.

### Things and connections

A **graph** consists of **vertices** (the things) and **edges** (the connections). We number the vertices from 0.

<figure>
<svg viewBox="0 0 560 150" width="560" role="img" aria-label="A graph with the vertices 0 to 5. Edges connect 0 and 1, 1 and 2, 0 and 3, 2 and 3, and 4 and 5." style="max-width:100%;height:auto">
<g fill="none" stroke="currentColor" stroke-width="1.5">
<path d="M98 40H182M218 40H302M80 58V102M97 114L303 46M418 80H482"/>
<circle cx="80" cy="40" r="18"/><circle cx="200" cy="40" r="18"/><circle cx="320" cy="40" r="18"/><circle cx="80" cy="120" r="18"/><circle cx="400" cy="80" r="18"/><circle cx="500" cy="80" r="18"/>
</g>
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="80" y="45">0</text><text x="200" y="45">1</text><text x="320" y="45">2</text><text x="80" y="125">3</text><text x="400" y="85">4</text><text x="500" y="85">5</text>
</g>
</svg>
<figcaption>Six machines and five cables. No path leads from 0 to 4.</figcaption>
</figure>

For each vertex, store the list of its neighbours. These are the **adjacency lists**:

| Vertex | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Neighbours | 1, 3 | 0, 2 | 1, 3 | 0, 2 | 5 | 4 |

| Kind of edge | Example | Store |
|---|---|---|
| Undirected | A cable | `next[a].push_back(b);` and `next[b].push_back(a);` |
| Directed | `a` calls `b` | Only `next[a].push_back(b);` |

### Search outward, one step at a time

**Breadth-first search** (BFS) visits the start, then everything one step away, then everything two steps away, and so on. A **queue** keeps the vertices in this order: new ones go in at the back, and the next one leaves at the front. `std::queue` has `push`, `front`, `pop` and `empty`.

Here is the search from vertex 0:

| Take from the queue | New neighbours | Their distance | Queue afterwards |
|---|---|---|---|
| 0 | 1, 3 | 1 | 1, 3 |
| 1 | 2 | 2 | 3, 2 |
| 3 | none, 2 is known | | 2 |
| 2 | none | | empty |

The first time you reach a vertex, you have found the shortest path to it. So set its distance **when you put it into the queue**, and never change it. The distance also tells you that the vertex is known: -1 means "not reached yet".

Each vertex enters the queue at most once, and each edge is looked at once from each side. For `V` vertices and `E` edges, that is O(V + E).

BFS counts steps. If the edges have different lengths, you need Dijkstra's algorithm from chapter 10.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <queue>
#include <utility>
#include <vector>

using Lists = std::vector<std::vector<int>>;

Lists neighbours(int n, const std::vector<std::pair<int, int>>& cables) {
    Lists next(n);
    for (const auto& [a, b] : cables) {
        next[a].push_back(b);
        next[b].push_back(a);
    }
    return next;
}

// The fewest steps from start to each vertex, or -1 if there is no path.
std::vector<int> steps_from(int start, const Lists& next) {
    std::vector<int> steps(next.size(), -1);
    std::queue<int> waiting;
    steps[start] = 0;
    waiting.push(start);
    while (!waiting.empty()) {
        int v = waiting.front();
        waiting.pop();
        for (int w : next[v]) {
            if (steps[w] != -1) continue;        // known already
            steps[w] = steps[v] + 1;
            waiting.push(w);
        }
    }
    return steps;
}

int main() {
    Lists next = neighbours(6, {{0, 1}, {1, 2}, {0, 3}, {2, 3}, {4, 5}});
    std::vector<int> steps = steps_from(0, next);
    assert(steps[0] == 0);
    assert(steps[2] == 2);
    assert(steps[4] == -1);
    for (int s : steps) std::cout << s << ' ';
    std::cout << '\n';
}
```

This program prints `0 1 2 1 -1 -1`.

### Practice

1. Remove the line `next[b].push_back(a);`. The cables now lead in one direction only. Which steps change, starting from 0? (None. Start from 2 instead.) Undo it.
2. For each vertex, also store from which one you reached it. Then print the path from 0 to 2.
3. What happens without the check for known vertices? (0 and 1 put each other into the queue forever.)

**Further reading:** [`std::queue`](https://en.cppreference.com/w/cpp/container/queue)

## Count hops through a service mesh
id: hop_counts
difficulty: easy
minutes: 15
concepts: BFS, adjacency lists, directed graphs, std::queue

A tracing tool shows how far each service is from the edge gateway. Services are numbered `0` to `n - 1`, and each pair `(a, b)` in `calls` means service `a` calls service `b` (a directed edge). Return a vector of `n` hop counts: the fewest calls needed to get from `source` to each service, `0` for `source` itself and `-1` for a service it can't reach. Calls may repeat and a service may call itself.

`n = 5`, `calls = {(0, 1), (1, 2), (0, 2), (3, 0)}`, `source = 0` gives `{0, 1, 1, -1, -1}`.

The grader sends 150 000 services and 300 000 calls, including long chains, so repeating a pass over all calls until nothing changes is too slow.

### Hints
- Build `std::vector<std::vector<int>> adj(n)` from `calls`, directed: `adj[a].push_back(b)` only.
- BFS from `source` with a `std::queue<int>`; set a service's count when you first push it.

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& calls, int source) {
    return {};
}
```

### Solution
```cpp
#include <queue>
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& calls, int source) {
    std::vector<std::vector<int>> adj(n);
    for (auto [a, b] : calls) adj[a].push_back(b);
    std::vector<int> hops(n, -1);
    std::queue<int> q;
    hops[source] = 0;
    q.push(source);
    while (!q.empty()) {
        int v = q.front();
        q.pop();
        for (int w : adj[v]) {
            if (hops[w] == -1) {
                hops[w] = hops[v] + 1;
                q.push(w);
            }
        }
    }
    return hops;
}
```

### Files
```python file=problem.py
import random
from collections import deque

from gymkit.spec import Problem


def reference(n, calls, source):
    adj = [[] for _ in range(n)]
    for a, b in calls:
        adj[a].append(b)
    hops = [-1] * n
    hops[source] = 0
    q = deque([source])
    while q:
        v = q.popleft()
        for w in adj[v]:
            if hops[w] == -1:
                hops[w] = hops[v] + 1
                q.append(w)
    return hops


def rand_case(seed, n, m, chain):
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    calls = [[order[i], order[i + 1]] for i in range(chain - 1)]
    while len(calls) < m:
        i, j = rng.randrange(chain), rng.randrange(chain)
        if rng.random() < 0.3:  # into services off the chain: reachable, but no shortcut
            calls.append([rng.randrange(n), order[rng.randrange(chain, n)] if chain < n else order[0]])
        else:  # backwards along the chain: no shortcut either
            calls.append([order[max(i, j)], order[min(i, j)]])
    rng.shuffle(calls)
    return {"n": n, "calls": calls, "source": order[0]}


def big():
    return rand_case(4, 150_000, 300_000, 100_000)


def extra():
    return [rand_case(s, 30, 50, 10) for s in range(4)] + [{**big(), "_name": "150k services, 300k calls"}]


CASES = [
    [5, [[0, 1], [1, 2], [0, 2], [3, 0]], 0],
    [1, [], 0],
    [3, [[0, 0], [0, 1], [0, 1]], 0],
    [4, [[1, 2], [2, 3]], 0],
    [4, [[3, 2], [2, 1], [1, 0]], 3],
]


def cases():
    return [dict(zip(["n", "calls", "source"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="hop_counts", title="Count hops through a service mesh", difficulty="easy",
                   summary="BFS, adjacency lists, directed graphs, std::queue", params=["n", "calls", "source"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto calls = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        auto source = gym::as<int>(args[2]);
        return gym::timed([&] { return solve(n, calls, source); });
    });
}
```

### Editorial
BFS is O(V + E): each service enters the queue once, and each call is examined once, when its caller leaves the queue. Relaxing every call until nothing changes (Bellman-Ford style) is O(V · E) on a chain: 10¹⁰ steps here. Setting the hop count when a service is **pushed** rather than popped keeps each one in the queue at most once, and since the queue holds services in nondecreasing distance, the first count assigned is the smallest. For weighted calls (latency instead of hops) BFS is wrong; that is Dijkstra, in the next chapter.

## Explore a map of cells
id: cpp_grid_search
minutes: 9
summary: Treat a grid as a graph without storing its edges, and find connected areas with a stack.
concepts: grids, DFS, stack, connected components, flood fill

**Goal:** find connected areas in a grid. You need adjacency lists and the idea of marking what you have reached.

A satellite image shows land and water, and you want to count the islands. Two land cells belong to the same island if you can walk from one to the other, up, down, left or right. This is a graph: the cells are the vertices, and neighbouring land cells are connected. But you don't have to store the edges, because you can compute them.

### The neighbours of a cell

```cpp
const int row_step[] = {-1, 1, 0, 0};
const int col_step[] = {0, 0, -1, 1};
for (int k = 0; k < 4; ++k) {
    int r = row + row_step[k];
    int c = col + col_step[k];
    // check r and c, then use them
}
```

Check a neighbour in this order:

| Check | Reason |
|---|---|
| 1. Inside the grid? | `grid[r]` with a wrong `r` is undefined behavior |
| 2. The right kind of cell? | Water isn't part of an island |
| 3. Reached before? | Otherwise, you go round in circles |

### Which cells belong together?

Here the distance doesn't matter, only whether you can get there. **Depth-first search** (DFS) follows one path as far as possible before it tries the next one. It uses a **stack**: the last cell you put on it is the first one you take off. A `std::vector` with `push_back`, `back` and `pop_back` does this.

| | BFS | DFS |
|---|---|---|
| Keeps the open cells in | A queue | A stack |
| Finds the fewest steps | Yes | **No** |
| Finds everything you can reach | Yes | Yes |

To count the areas, go through all cells. Each land cell that you haven't reached yet starts a new area. Search from there, and mark everything you reach.

**Mark a cell when you put it on the stack**, not when you take it off. Otherwise, several neighbours can add the same cell before its turn comes.

You could also write DFS as a function that calls itself. That is shorter, but each call needs room on the call stack. An island with a million cells can use it up, and the program crashes.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

// The sizes of all connected areas of '#', in the order they are found.
std::vector<int> island_sizes(std::vector<std::string> grid) {     // a copy that we mark
    const int row_step[] = {-1, 1, 0, 0};
    const int col_step[] = {0, 0, -1, 1};
    int rows = static_cast<int>(grid.size());
    std::vector<int> sizes;
    for (int row = 0; row < rows; ++row) {
        for (int col = 0; col < static_cast<int>(grid[row].size()); ++col) {
            if (grid[row][col] != '#') continue;
            grid[row][col] = '.';                                  // marks the cell as reached
            std::vector<std::pair<int, int>> open{{row, col}};
            int size = 0;
            while (!open.empty()) {
                auto [r0, c0] = open.back();
                open.pop_back();
                ++size;
                for (int k = 0; k < 4; ++k) {
                    int r = r0 + row_step[k], c = c0 + col_step[k];
                    if (r < 0 || r >= rows || c < 0 || c >= static_cast<int>(grid[r].size())) continue;
                    if (grid[r][c] != '#') continue;               // water, or reached before
                    grid[r][c] = '.';
                    open.push_back({r, c});
                }
            }
            sizes.push_back(size);
        }
    }
    return sizes;
}

int main() {
    assert(island_sizes({}).empty());
    assert((island_sizes({"#.", ".#"}) == std::vector<int>{1, 1}));   // diagonal isn't connected
    for (int size : island_sizes({"##..#", ".#..#", "...##"})) std::cout << size << ' ';
    std::cout << '\n';
}
```

This program prints `3 4`.

### Practice

1. Let diagonal neighbours count, too. You need eight steps instead of four. What does the second check have to expect now? (One area of size 2.)
2. Move the line `grid[r][c] = '.';` to the place where a cell is taken off the stack. For a full 3 × 3 grid, the size is then larger than 9, because cells are counted twice. Undo it.
3. Find the fewest steps from the top left cell to the bottom right one, walking on `.` only. Which of the two searches do you need?

**Further reading:** [Flood fill](https://en.wikipedia.org/wiki/Flood_fill)

## Merge groups with union-find
id: cpp_union_find
minutes: 9
summary: Answer "are these in the same group?" while groups keep merging, in almost constant time.
concepts: union-find, disjoint sets, path compression, union by size

**Goal:** keep track of groups while new connections arrive. You need graphs and classes with an invariant.

A shop wants to know which accounts belong to the same person. Now and then, two accounts turn out to share an email address or a phone number. In between, someone asks: do accounts 17 and 4032 belong together? You could search the graph for each question, but with a million accounts, that takes too long. A search also computes much more than you need: you don't want the path, only yes or no.

### Give each group a representative

Each member points to another member of its group, its **parent**. If you follow the parents, you end at a member that points to itself. This is the **root**, and it stands for the group. Two members belong together if they have the same root.

<figure>
<svg viewBox="0 0 560 190" width="560" role="img" aria-label="Left: 1 and 2 point to 0, and 4 points to 3. Right, after unite(2, 4): 3 also points to 0, so all belong to the root 0." style="max-width:100%;height:auto">
<g fill="none" stroke="currentColor" stroke-width="1.5">
<circle cx="80" cy="50" r="17"/><circle cx="45" cy="115" r="17"/><circle cx="115" cy="115" r="17"/><circle cx="200" cy="50" r="17"/><circle cx="200" cy="115" r="17"/>
<path d="M53 100L70 68M62 73l8-5 1 9M107 100L90 68M89 77l1-9 8 5M200 98V70M195 77l5-7 5 7"/>
<path d="M255 85H305M298 80l7 5-7 5"/>
<circle cx="420" cy="50" r="17"/><circle cx="350" cy="115" r="17"/><circle cx="420" cy="115" r="17"/><circle cx="490" cy="115" r="17"/><circle cx="490" cy="170" r="17"/>
<path d="M362 103L406 63M398 65l8-2-1 8M420 98V70M415 77l5-7 5 7M478 103L434 63M435 71l-1-8 8 2M490 153V135M485 142l5-7 5 7"/>
</g>
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="80" y="55">0</text><text x="45" y="120">1</text><text x="115" y="120">2</text><text x="200" y="55">3</text><text x="200" y="120">4</text>
<text x="420" y="55">0</text><text x="350" y="120">1</text><text x="420" y="120">2</text><text x="490" y="120">3</text><text x="490" y="175">4</text>
<text x="280" y="70" font-size="12">unite(2, 4)</text>
</g>
</svg>
<figcaption>To merge two groups, one root gets the other root as its parent. Nobody else changes.</figcaption>
</figure>

| Operation | Steps |
|---|---|
| `find(x)` | Follow the parents to the root |
| `unite(a, b)` | Find both roots. If they differ, make one the parent of the other. |
| Same group? | `find(a) == find(b)` |

One vector holds all of it: `parent_[x]`. At the start, everyone is their own root.

### Keep the paths short

If you merge carelessly, you can get a long chain, and `find` takes O(n). Two small rules prevent that:

| Rule | Effect |
|---|---|
| **Union by size:** the root of the smaller group gets the new parent | A path gets longer only if the group at least doubles, so it has at most log₂ n steps |
| **Path compression:** while walking to the root, let members point further up | The next `find` for them is shorter |

With both, an operation takes almost constant time on average, even for millions of members. The structure is called **union-find** or a **disjoint-set forest**.

### What it can't do

It can only merge. Splitting a group isn't possible, and it doesn't list the members of a group. If you have all connections from the start and need the answer once, a simple search is enough.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <numeric>
#include <utility>
#include <vector>

class Groups {
public:
    explicit Groups(int n) : parent_(n), size_(n, 1), count_(n) {
        std::iota(parent_.begin(), parent_.end(), 0);    // 0, 1, 2, ...: each its own root
    }

    int find(int x) {
        while (parent_[x] != x) {
            parent_[x] = parent_[parent_[x]];            // skip one step next time
            x = parent_[x];
        }
        return x;
    }

    // Returns false if a and b were in the same group already.
    bool unite(int a, int b) {
        a = find(a);
        b = find(b);
        if (a == b) return false;
        if (size_[a] < size_[b]) std::swap(a, b);        // a is the larger group
        parent_[b] = a;
        size_[a] += size_[b];
        --count_;
        return true;
    }

    int size_of(int x) { return size_[find(x)]; }
    int count() const { return count_; }

private:
    std::vector<int> parent_;
    std::vector<int> size_;                              // only correct for roots
    int count_;                                          // number of groups
};

int main() {
    Groups accounts(6);
    assert(accounts.unite(0, 1));
    assert(accounts.unite(2, 3));
    assert(accounts.unite(1, 3));                        // merges two pairs
    assert(!accounts.unite(0, 2));                       // together already
    assert(accounts.find(0) == accounts.find(3));
    assert(accounts.find(4) != accounts.find(5));
    std::cout << accounts.count() << " groups, one of " << accounts.size_of(2) << '\n';
}
```

This program prints `3 groups, one of 4`.

`std::iota` from `<numeric>` fills a range with increasing numbers.

### Practice

1. Why would it be wrong to write `parent_[b] = a;` before looking for the roots? (`b` would leave its old group instead of bringing it along.)
2. `unite` returns `false` if an edge closes a cycle, a path that ends where it began. Use this to find the first cable in a list that isn't needed to connect the machines.
3. Remove both rules and call `unite(1, 0)`, `unite(2, 0)` and so on, up to 50,000. This builds one long chain. Compare the running time.

**Further reading:** [Disjoint-set data structure](https://en.wikipedia.org/wiki/Disjoint-set_data_structure)

## Track replica groups as links appear
id: link_groups
difficulty: medium
minutes: 18
concepts: union-find, path compression, union by size, std::array

A storage cluster discovers replication links one at a time, and the control plane keeps asking which nodes share data. Nodes are `0` to `n - 1`. Process `ops` in order; each op is `{kind, a, b}`:

- `{0, a, b}`: link nodes `a` and `b` (their groups merge). No output.
- `{1, a, b}`: output `1` if `a` and `b` are in the same group, else `0`.
- `{2, a, b}`: output the number of nodes in `a`'s group (`b` is unused).

Return the outputs in order. `n = 4`, ops `{0,0,1} {1,0,1} {1,1,2} {0,2,3} {0,1,3} {2,2,0} {1,0,2}` give `{1, 0, 4, 1}`.

The grader sends 200 000 nodes and 250 000 ops. Relabeling every member of a group on each merge is too slow when one group keeps growing.

### Hints
- Keep `parent` and `size` vectors. `find` follows parents to the root and halves the path as it goes.
- In `unite`, find both roots first; if they differ, attach the smaller-size root to the larger and add the sizes.

### Starter
```cpp
#include <array>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::array<int, 3>>& ops) {
    return {};
}
```

### Solution
```cpp
#include <array>
#include <numeric>
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::array<int, 3>>& ops) {
    std::vector<int> parent(n), size(n, 1);
    std::iota(parent.begin(), parent.end(), 0);
    auto find = [&](int x) {
        while (parent[x] != x) {
            parent[x] = parent[parent[x]];
            x = parent[x];
        }
        return x;
    };
    std::vector<int> out;
    for (const auto& [kind, a, b] : ops) {
        if (kind == 0) {
            int ra = find(a), rb = find(b);
            if (ra == rb) continue;
            if (size[ra] < size[rb]) std::swap(ra, rb);
            parent[rb] = ra;
            size[ra] += size[rb];
        } else if (kind == 1) {
            out.push_back(find(a) == find(b) ? 1 : 0);
        } else {
            out.push_back(size[find(a)]);
        }
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(n, ops):
    parent = list(range(n))
    size = [1] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    out = []
    for kind, a, b in ops:
        if kind == 0:
            ra, rb = find(a), find(b)
            if ra != rb:
                if size[ra] < size[rb]:
                    ra, rb = rb, ra
                parent[rb] = ra
                size[ra] += size[rb]
        elif kind == 1:
            out.append(1 if find(a) == find(b) else 0)
        else:
            out.append(size[find(a)])
    return out


def rand_case(seed, n, m, hub):
    rng = random.Random(seed)
    ops = []
    for i in range(m):
        r = rng.random()
        if r < 0.5:
            a = rng.randrange(n)
            # every other link joins the growing hub group: a naive relabel copies it again and again
            b = rng.randrange(hub) if hub and i % 2 else rng.randrange(n)
            ops.append([0, a, b])
        elif r < 0.85:
            ops.append([1, rng.randrange(n), rng.randrange(n)])
        else:
            ops.append([2, rng.randrange(n), 0])
    return {"n": n, "ops": ops}


def big():
    return rand_case(6, 200_000, 250_000, 50)


def extra():
    return [rand_case(s, 12, 40, 0) for s in range(4)] + [{**big(), "_name": "200k nodes, 250k ops"}]


CASES = [
    [4, [[0, 0, 1], [1, 0, 1], [1, 1, 2], [0, 2, 3], [0, 1, 3], [2, 2, 0], [1, 0, 2]]],
    [1, [[1, 0, 0], [2, 0, 0], [0, 0, 0], [2, 0, 0]]],
    [3, [[0, 0, 1], [0, 1, 0], [2, 1, 0], [1, 2, 2]]],
    [5, []],
]


def cases():
    return [dict(zip(["n", "ops"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="link_groups", title="Track replica groups as links appear", difficulty="medium",
                   summary="union-find, path compression, union by size, std::array", params=["n", "ops"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto ops = gym::as<std::vector<std::array<int, 3>>>(args[1]);
        return gym::timed([&] { return solve(n, ops); });
    });
}
```

### Editorial
Labeling every node with its group id makes queries O(1) but a merge O(n): with one group that keeps absorbing nodes, 125 000 merges copy up to 200 000 labels each. Relabeling only the smaller group is a real technique (O(n log n) in total, since a node changes group only when its group at least doubles), but it needs member lists. Union-find gets the same bound with two arrays: union by size limits depth to log₂ n, and path halving flattens the trees as they are used, for nearly constant amortized time per op. The output for kind 2 reads the size at the **root**: sizes stored at non-root nodes are stale after a merge.

## Keep sums that change
id: cpp_fenwick
minutes: 10
summary: Change single values and still get the sum of any range in O(log n), with a Fenwick tree.
concepts: Fenwick tree, binary indexed tree, lowest set bit, prefix sums

**Goal:** answer questions about sums while the values change. You need prefix sums from chapter 8.

A dashboard counts requests per second and shows totals for any period. Some servers report late, so counts from the past still change. There are two simple solutions, and each is slow at one of the two operations:

| Structure | Change one value | Sum of a range |
|---|---|---|
| Plain vector | O(1) | O(n) |
| Prefix sums | O(n): all later totals change | O(1) |
| **Fenwick tree** | O(log n) | O(log n) |

### Store sums of blocks

A **Fenwick tree** is a vector in which each entry holds the sum of a block of values. The blocks have the lengths 1, 2, 4, 8 and so on. Count the values from 1. Entry `i` then holds the block that **ends** at `i`:

| Entry | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Length of the block | 1 | 2 | 1 | 4 | 1 | 2 | 1 | 8 |
| Holds values | 1 | 1–2 | 3 | 1–4 | 5 | 5–6 | 7 | 1–8 |

The length is the largest power of two that divides `i`. In binary, this is the lowest bit that is 1. A short expression computes it:

| `i` | Binary | `i & -i` |
|---|---|---|
| 6 | 110 | 2 |
| 7 | 111 | 1 |
| 12 | 1100 | 4 |

You don't have to work out why this is so to use it. `&` keeps the bits that are 1 in both numbers, and negative numbers are stored in such a way that only this one bit is left.

### Two loops

**Sum of the first 7 values:** take the block that ends at 7, then the one that ends just before it, and so on.

| `i` | Block | Next `i` |
|---|---|---|
| 7 | 7 | 7 − 1 = 6 |
| 6 | 5–6 | 6 − 2 = 4 |
| 4 | 1–4 | 4 − 4 = 0, done |

**Change value 5:** update every block that contains it.

| `i` | Block | Next `i` |
|---|---|---|
| 5 | 5 | 5 + 1 = 6 |
| 6 | 5–6 | 6 + 2 = 8 |
| 8 | 1–8 | 16, past the end, done |

Both loops take at most about log₂ n steps: 20 for a million values. As with prefix sums, the sum of `[from, to)` is the difference of two sums.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <vector>

// Sums of values at the positions 0 to n - 1, all 0 at the start.
class Fenwick {
public:
    explicit Fenwick(int n) : blocks_(n + 1, 0) {}

    void add(int position, long long change) {
        int size = static_cast<int>(blocks_.size());
        for (int i = position + 1; i < size; i += i & -i) blocks_[i] += change;
    }

    // The sum of the first count values.
    long long first(int count) const {
        long long sum = 0;
        for (int i = count; i > 0; i -= i & -i) sum += blocks_[i];
        return sum;
    }

    // The sum of the positions [from, to).
    long long range(int from, int to) const { return first(to) - first(from); }

private:
    std::vector<long long> blocks_;      // blocks_[i]: the block that ends at value i, counted from 1
};

int main() {
    Fenwick requests(8);
    for (int second : {1, 1, 3, 6, 7}) requests.add(second, 1);
    assert(requests.range(0, 8) == 5);
    assert(requests.range(1, 4) == 3);

    requests.add(3, 10);                 // a late report
    requests.add(1, -1);                 // a correction
    assert(requests.range(1, 4) == 12);
    assert(requests.range(5, 5) == 0);
    std::cout << requests.first(8) << '\n';
}
```

This program prints `14`.

Inside, the entries are counted from 1, because `i & -i` is 0 for `i = 0`, and the loop in `add` would never end. The class hides this: its users count from 0.

### Practice

1. In `add`, start at `position` instead of `position + 1`. What happens for position 0? (An endless loop.) Undo it.
2. Add `void set(int position, long long value)`. How do you find out the old value?
3. Which of these can you answer with a Fenwick tree: the sum, the number of errors, the largest value of any range? (Not the largest value: you can't subtract the maximum of one range from that of another. A **segment tree** can do it.)

**Further reading:** [Fenwick tree](https://en.wikipedia.org/wiki/Fenwick_tree)

## Count requests with late updates
id: live_counts
difficulty: medium
minutes: 18
concepts: Fenwick tree, prefix sums, long long, std::array

A dashboard shows how many requests a service handled between two seconds of the day. Counters from slow regions arrive late, so past seconds keep changing. Seconds are `0` to `n - 1`, all starting at zero. Process `ops` in order; each op is `{kind, x, y}`:

- `{0, t, c}`: add `c` requests to second `t`. `c` can be negative (a correction) and up to 10⁹ in size.
- `{1, l, r}`: output the total over seconds `l` to `r - 1` (half-open, `0 ≤ l ≤ r ≤ n`).

Return the outputs in order. `n = 5`, ops `{0,1,4} {0,3,2} {1,0,5} {1,2,4} {0,1,-1} {1,1,2}` give `{6, 2, 3}`.

The grader sends 200 000 seconds and 250 000 ops, a fifth of them updates. Summing the range on each query, or rebuilding a prefix array after each update, is too slow.

### Hints
- A Fenwick tree with `long long` nodes: `add(t, c)` on updates, `prefix(r) - prefix(l)` on queries.
- Keep it 1-based inside: node `i` covers `i & -i` elements ending at `i`.

### Starter
```cpp
#include <array>
#include <vector>

std::vector<long long> solve(int n, const std::vector<std::array<long long, 3>>& ops) {
    return {};
}
```

### Solution
```cpp
#include <array>
#include <vector>

std::vector<long long> solve(int n, const std::vector<std::array<long long, 3>>& ops) {
    std::vector<long long> tree(n + 1, 0);
    auto prefix = [&](long long count) {
        long long s = 0;
        for (long long i = count; i > 0; i -= i & -i) s += tree[i];
        return s;
    };
    std::vector<long long> out;
    for (const auto& [kind, x, y] : ops) {
        if (kind == 0) {
            for (long long i = x + 1; i <= n; i += i & -i) tree[i] += y;
        } else {
            out.push_back(prefix(y) - prefix(x));
        }
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(n, ops):
    tree = [0] * (n + 1)

    def prefix(count):
        s = 0
        while count > 0:
            s += tree[count]
            count -= count & -count
        return s

    out = []
    for kind, x, y in ops:
        if kind == 0:
            i = x + 1
            while i <= n:
                tree[i] += y
                i += i & -i
        else:
            out.append(prefix(y) - prefix(x))
    return out


def rand_case(seed, n, m, top, wide=0.5, updates=0.5):
    rng = random.Random(seed)
    ops = []
    for _ in range(m):
        if rng.random() < updates:
            ops.append([0, rng.randrange(n), rng.randrange(-top // 10, top + 1)])
        else:
            a, b = rng.randrange(n + 1), rng.randrange(n + 1)
            if rng.random() < wide:  # wide ranges: summing them one by one is slow
                a, b = rng.randrange(n // 20 + 1), n - rng.randrange(n // 20 + 1)
            ops.append([1, min(a, b), max(a, b)])
    return {"n": n, "ops": ops}


def big():
    return rand_case(3, 200_000, 250_000, 1_000_000_000, wide=0.9, updates=0.2)


def extra():
    return [rand_case(s, 9, 40, 20) for s in range(4)] + [{**big(), "_name": "200k seconds, 250k ops"}]


CASES = [
    [5, [[0, 1, 4], [0, 3, 2], [1, 0, 5], [1, 2, 4], [0, 1, -1], [1, 1, 2]]],
    [1, [[1, 0, 1], [0, 0, 1000000000], [0, 0, 1000000000], [0, 0, 1000000000], [1, 0, 1], [1, 1, 1]]],
    [3, [[1, 0, 0], [1, 3, 3]]],
]


def cases():
    return [dict(zip(["n", "ops"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="live_counts", title="Count requests with late updates", difficulty="medium",
                   summary="Fenwick tree, prefix sums, long long, std::array", params=["n", "ops"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto ops = gym::as<std::vector<std::array<long long, 3>>>(args[1]);
        return gym::timed([&] { return solve(n, ops); });
    });
}
```

### Editorial
With one array of counts, an update is O(1) and a query O(n); with a prefix array, a query is O(1) and an update O(n). Either way 125 000 operations of the slow kind cost about 10¹⁰ steps. The Fenwick tree makes both O(log n), about 18 steps each for 200 000 seconds. The second fixed case adds 3 × 10⁹ to one second: 32-bit nodes overflow there. Corrections are just negative updates, since a Fenwick tree only needs addition and subtraction.

## Chapter 9 review
id: cpp_structures_review
minutes: 5
summary: How to recognize the right structure, and what to do when the operations come in the wrong order.
concepts: review, graphs, choosing a data structure

**Goal:** choose between the structures of this chapter. The next lab needs one of them and an idea.

### What is the question?

| Question | Use | Cost |
|---|---|---|
| What is the fewest number of steps? | Breadth-first search | O(V + E) for one start |
| What can I reach? Which areas are connected? | Any search, once | O(V + E) for all areas |
| Are these two connected, while connections **are added**? | Union-find | Almost O(1) for each operation |
| The sum of a range, values never change | Prefix sums | O(1) for each question |
| The sum of a range, values change | Fenwick tree | O(log n) for each operation |

### Common mistakes

| Symptom | Likely cause |
|---|---|
| The search never ends | Reached vertices aren't marked |
| It is slow or uses a lot of memory | Marked when taken out instead of when put in |
| Some paths are missing | An undirected edge was stored in one direction only |
| Wrong group sizes | The size was read from a member instead of its root |
| Wrong totals for large inputs | `int` instead of `long long` |

### If the order doesn't suit you

Each structure supports certain changes. Union-find can merge groups but not split them. Prefix sums allow no change at all. Before you look for a more powerful structure, ask two questions:

1. **Do I know all operations in advance?** Then you may process them in a different order and put the answers in the right place at the end. Sorting the questions is one example.
2. **What would be easy instead?** Describe the operation that the structure does well. Is there a way to look at the problem in which only this operation occurs?

## Follow a failing network
id: failing_links
difficulty: medium
minutes: 30
summary: Report into how many parts a network falls apart while its links fail one after the other.
concepts: mixed practice

A network has `n` machines, numbered from 0 to `n - 1`, and a list of links. The link `(a, b)` connects the machines `a` and `b` in both directions. Then links fail, one after the other. `failures` contains the indexes of these links in the list, in the order of their failure. Each index occurs at most once.

After each failure, count the **parts** of the network. Two machines are in the same part if they are connected, directly or through others. A machine without any links is a part of its own. Return one number for each failure.

With `n = 4`, the links `(0, 1)`, `(1, 2)`, `(2, 0)`, `(2, 3)` and the failures `{0, 3, 1}`:

| Failed link | Links left | Parts | Number |
|---|---|---|---|
| 0: `(0, 1)` | `(1, 2)`, `(2, 0)`, `(2, 3)` | {0, 1, 2, 3} | 1 |
| 3: `(2, 3)` | `(1, 2)`, `(2, 0)` | {0, 1, 2}, {3} | 2 |
| 1: `(1, 2)` | `(2, 0)` | {0, 2}, {1}, {3} | 3 |

The result is `{1, 2, 3}`. The same two machines can be connected by several links, and a link can connect a machine to itself.

There can be 100 000 machines, 200 000 links and 200 000 failures. Searching the whole network after each failure is too slow.

### Hints
- You know all failures before you have to give the first answer.
- A failing link can split a part. Which structure from this chapter handles the opposite event well?
- Imagine a video of the failures. What happens to the links when you play it backwards, and what does the network look like at the start of that video?

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& links, const std::vector<int>& failures) {
    return {};
}
```

### Solution
```cpp
#include <numeric>
#include <utility>
#include <vector>

class Groups {
public:
    explicit Groups(int n) : parent_(n), size_(n, 1), count_(n) {
        std::iota(parent_.begin(), parent_.end(), 0);
    }

    void unite(int a, int b) {
        a = find(a);
        b = find(b);
        if (a == b) return;
        if (size_[a] < size_[b]) std::swap(a, b);
        parent_[b] = a;
        size_[a] += size_[b];
        --count_;
    }

    int count() const { return count_; }

private:
    int find(int x) {
        while (parent_[x] != x) {
            parent_[x] = parent_[parent_[x]];
            x = parent_[x];
        }
        return x;
    }

    std::vector<int> parent_, size_;
    int count_;
};

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& links, const std::vector<int>& failures) {
    std::vector<bool> fails(links.size(), false);
    for (int i : failures) fails[i] = true;

    Groups parts(n);                                     // the network after the last failure
    for (std::size_t i = 0; i < links.size(); ++i) {
        if (!fails[i]) parts.unite(links[i].first, links[i].second);
    }

    std::vector<int> out(failures.size());
    for (std::size_t k = failures.size(); k-- > 0;) {    // backwards: repair one link after the other
        out[k] = parts.count();
        const auto& [a, b] = links[failures[k]];
        parts.unite(a, b);
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(n, links, failures):
    parent, parts, failed = list(range(n)), n, set(failures)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def unite(link):
        a, b = find(link[0]), find(link[1])
        parent[a] = b
        return a != b

    for i, link in enumerate(links):
        if i not in failed:
            parts -= unite(link)
    out = []
    for i in reversed(failures):
        out.append(parts)
        parts -= unite(links[i])
    return out[::-1]


CASES = [
    [4, [[0, 1], [1, 2], [2, 0], [2, 3]], [0, 3, 1]],
    [1, [], []],
    [1, [[0, 0]], [0]],
    [3, [[0, 1], [0, 1], [1, 2]], [0, 1]],
    [3, [[0, 1], [0, 1], [1, 2]], [1, 2, 0]],
    [5, [[0, 1]], [0]],
    [6, [[0, 1], [2, 3], [4, 5], [1, 2], [3, 4]], [3, 4, 0, 1, 2]],
    [4, [[0, 1], [2, 3]], []],
]


def generated(rng, n, m, k):
    return {"n": n, "links": [[rng.randrange(n), rng.randrange(n)] for _ in range(m)],
            "failures": rng.sample(range(m), k)}


def big(seed=0):
    rng = random.Random(seed)
    n = 100_000
    links = [[i, i + 1] for i in range(n - 1)] + [[rng.randrange(n), rng.randrange(n)] for _ in range(n + 1)]
    return {"n": n, "links": links, "failures": rng.sample(range(2 * n), 2 * n)}


def cases():
    rng = random.Random(9)
    out = [{"n": n, "links": links, "failures": failures} for n, links, failures in CASES]
    for _ in range(20):
        m = rng.randrange(1, 20)
        out.append(generated(rng, rng.randrange(1, 12), m, rng.randrange(m + 1)))
    return out + [{**big(1), "_name": "100 000 machines, 200 000 failures"}]


def build():
    return Problem(slug='failing_links', title='Follow a failing network', difficulty='medium', summary='mixed practice',
                   params=['n', 'links', 'failures'], reference=reference, functional_cases=cases,
                   performance_case=big, time_limit_ms={"cpp": 300})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto links = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        auto failures = gym::as<std::vector<int>>(args[2]);
        return gym::timed([&] { return solve(n, links, failures); });
    });
}
```

### Editorial
Union-find can merge groups but not split them. Seen backwards, though, each failure is a repair, and a repair merges at most two parts. So start with the network after the last failure, which has only the links that never fail. Then go through the failures from the last to the first.

The order inside the loop matters. The answer for failure `k` describes the network **after** it, so count first and then put the link back. Exchanging the two lines gives the numbers before each failure.

`unite` reduces the count only if the two roots differ. This covers double links and links from a machine to itself: they never change the number of parts.

`for (std::size_t k = failures.size(); k-- > 0;)` runs from the last index down to 0. The usual `k >= 0` would always be true for an unsigned type.

This works because all failures are known in advance. Processing the operations in another order than they arrive is called working **offline**. The total time is almost linear, while a search after each failure takes O(V + E) every time.

# 10 · Advanced algorithms
Weighted shortest paths, dependency orders, dynamic programming and binary search on the answer.

## Find the cheapest path
id: cpp_dijkstra
minutes: 11
summary: Find the cheapest path through a network whose connections have different costs, with Dijkstra's algorithm.
concepts: Dijkstra, priority_queue, weighted graphs, path reconstruction

**Goal:** find the cheapest path when each connection has its own cost. You need adjacency lists, breadth-first search (chapter 9) and `std::priority_queue` (chapter 7).

Data travels between five regions. The direct link from region 0 to region 1 takes 40 ms. The detour through region 2 takes 10 ms and then 20 ms, so it is faster although it has more steps. Breadth-first search counts steps and would choose the direct link.

<figure>
<svg viewBox="0 0 560 190" width="560" role="img" aria-label="Directed links with their times: 0 to 1 takes 40, 0 to 2 takes 10, 2 to 1 takes 20, 1 to 3 takes 5, 2 to 3 takes 60, 3 to 4 takes 1." style="max-width:100%;height:auto">
<defs><marker id="dj-a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="currentColor"/></marker></defs>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<circle cx="50" cy="95" r="18"/><circle cx="210" cy="35" r="18"/><circle cx="210" cy="155" r="18"/><circle cx="370" cy="95" r="18"/><circle cx="510" cy="95" r="18"/>
<path marker-end="url(#dj-a)" d="M67 89L191 42"/><path marker-end="url(#dj-a)" d="M67 101L191 148"/><path marker-end="url(#dj-a)" d="M210 137V55"/><path marker-end="url(#dj-a)" d="M227 41L351 88"/><path marker-end="url(#dj-a)" d="M227 149L351 102"/><path marker-end="url(#dj-a)" d="M388 95H490"/>
</g>
<g font-family="monospace" font-size="15" fill="currentColor" stroke="none" text-anchor="middle">
<text x="50" y="100">0</text><text x="210" y="40">1</text><text x="210" y="160">2</text><text x="370" y="100">3</text><text x="510" y="100">4</text>
<text x="120" y="56">40</text><text x="120" y="142">10</text><text x="228" y="100">20</text><text x="300" y="56">5</text><text x="300" y="142">60</text><text x="438" y="86">1</text>
</g>
</svg>
<figcaption>Five regions. Each arrow is a link with its time in milliseconds.</figcaption>
</figure>

A graph whose edges have a cost is a **weighted graph**. Its adjacency lists store two things for each edge: the vertex it leads to and the cost.

### Always continue from the nearest vertex

**Dijkstra's algorithm** keeps the smallest distance found so far for each vertex. It repeats two steps:

1. Take the vertex with the smallest distance that isn't finished yet. Its distance is now final.
2. Look at each edge that leaves it. If the path through this vertex is cheaper than the best one known for the neighbour, store the new distance.

Why is the distance final? Every other path would have to go through a vertex that is at least as far away, and no edge makes a path cheaper. This only holds if **no cost is negative**. For negative costs there are other algorithms, such as Bellman-Ford.

### A heap that contains outdated entries

A `std::priority_queue` finds the nearest vertex quickly, but it can't change an entry that is already inside. So push a second entry when a distance improves. The better one comes out first. When the old one follows later, it no longer matches the stored distance, and you skip it.

Each entry is a pair `(distance, vertex)`. Pairs are compared by their first member, so the distance has to come first. Here is the whole run:

| Taken from the heap | New distances | Heap afterwards |
|---|---|---|
| `(0, 0)` | 1: 40, 2: 10 | `(10, 2)` `(40, 1)` |
| `(10, 2)` | 1: 30, 3: 70 | `(30, 1)` `(40, 1)` `(70, 3)` |
| `(30, 1)` | 3: 35 | `(35, 3)` `(40, 1)` `(70, 3)` |
| `(35, 3)` | 4: 36 | `(36, 4)` `(40, 1)` `(70, 3)` |
| `(36, 4)` | none | `(40, 1)` `(70, 3)` |
| `(40, 1)` | outdated, 1 has 30 | `(70, 3)` |
| `(70, 3)` | outdated, 3 has 35 | empty |

Each edge adds at most one entry, and each heap operation takes O(log n). For `V` vertices and `E` edges, that is O((V + E) log V).

To print the path as well, remember for each vertex **from where** you reached it. Then follow these entries from the target back to the start and reverse the result.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

struct Link {
    int to;
    long long ms;
};

const long long UNREACHED = std::numeric_limits<long long>::max();

struct Result {
    std::vector<long long> dist;
    std::vector<int> from;          // the vertex before this one, or -1
};

Result cheapest_from(int start, const std::vector<std::vector<Link>>& links) {
    Result r{std::vector<long long>(links.size(), UNREACHED), std::vector<int>(links.size(), -1)};
    using Entry = std::pair<long long, int>;     // (distance, vertex)
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> heap;    // smallest first
    r.dist[start] = 0;
    heap.push({0, start});
    while (!heap.empty()) {
        auto [d, v] = heap.top();
        heap.pop();
        if (d != r.dist[v]) continue;            // outdated
        for (const Link& link : links[v]) {
            if (d + link.ms < r.dist[link.to]) {
                r.dist[link.to] = d + link.ms;
                r.from[link.to] = v;
                heap.push({r.dist[link.to], link.to});
            }
        }
    }
    return r;
}

int main() {
    std::vector<std::vector<Link>> links(5);
    links[0] = {{1, 40}, {2, 10}};
    links[1] = {{3, 5}};
    links[2] = {{1, 20}, {3, 60}};
    links[3] = {{4, 1}};

    Result r = cheapest_from(0, links);
    assert(r.dist[1] == 30);
    assert(r.dist[4] == 36);
    assert(cheapest_from(4, links).dist[0] == UNREACHED);

    std::vector<int> path;
    for (int v = 4; v != -1; v = r.from[v]) path.push_back(v);
    std::reverse(path.begin(), path.end());
    std::cout << r.dist[4] << " ms:";
    for (int v : path) std::cout << ' ' << v;
    std::cout << '\n';
}
```

This program prints `36 ms: 0 2 1 3 4`.

The distances are `long long`: 100 000 edges that cost a million each add up to 10¹¹, which doesn't fit into an `int`.

### Practice

1. Change the time of the link from 0 to 1 to 25. What are the path and its time now? (0, 1, 3, 4 in 31 ms.) Undo it.
2. Count how many entries are skipped as outdated. (Two, as in the table.)
3. Remove the line that skips outdated entries. Does the result change? (No. The edges are only looked at more often, which can take much longer in a large network.)

**Further reading:** [`std::priority_queue`](https://en.cppreference.com/w/cpp/container/priority_queue)

## Find the cheapest replication routes
id: cheapest_route
difficulty: medium
minutes: 20
concepts: Dijkstra, priority_queue, long long, adjacency lists

A backup system copies data from one data center to all others over metered links. Data centers are `0` to `n - 1`, and each link `{a, b, cost}` sends data from `a` to `b` at a non-negative `cost` (up to 10⁶; links are one-way and may repeat). Return a vector of `n` costs: the cheapest total cost from `source` to each data center, `0` for `source`, `-1` if unreachable.

`n = 4`, links `{0,1,5} {0,2,1} {2,1,2} {1,3,1}`, `source = 0` gives `{0, 3, 1, 4}`.

The grader sends 100 000 data centers and 250 000 links, with routes over 10⁵ links whose totals don't fit in `int`. Scanning every data center to pick the next one, or relaxing all links until nothing changes, is too slow.

### Hints
- Adjacency lists of `(to, cost)`; `dist` as `long long`, starting at a large value.
- A `std::priority_queue` of `(distance, vertex)` with `std::greater<>`; skip an entry whose distance is larger than `dist[v]`.

### Starter
```cpp
#include <array>
#include <vector>

std::vector<long long> solve(int n, const std::vector<std::array<int, 3>>& links, int source) {
    return {};
}
```

### Solution
```cpp
#include <array>
#include <functional>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

std::vector<long long> solve(int n, const std::vector<std::array<int, 3>>& links, int source) {
    std::vector<std::vector<std::pair<int, int>>> adj(n);
    for (const auto& [a, b, cost] : links) adj[a].push_back({b, cost});
    const long long INF = std::numeric_limits<long long>::max();
    std::vector<long long> dist(n, INF);
    using Item = std::pair<long long, int>;
    std::priority_queue<Item, std::vector<Item>, std::greater<>> heap;
    dist[source] = 0;
    heap.push({0, source});
    while (!heap.empty()) {
        auto [d, v] = heap.top();
        heap.pop();
        if (d != dist[v]) continue;
        for (auto [w, cost] : adj[v]) {
            if (d + cost < dist[w]) {
                dist[w] = d + cost;
                heap.push({dist[w], w});
            }
        }
    }
    for (auto& d : dist) if (d == INF) d = -1;
    return dist;
}
```

### Files
```python file=problem.py
import heapq
import random

from gymkit.spec import Problem


def reference(n, links, source):
    adj = [[] for _ in range(n)]
    for a, b, c in links:
        adj[a].append((b, c))
    INF = float("inf")
    dist = [INF] * n
    dist[source] = 0
    heap = [(0, source)]
    while heap:
        d, v = heapq.heappop(heap)
        if d != dist[v]:
            continue
        for w, c in adj[v]:
            if d + c < dist[w]:
                dist[w] = d + c
                heapq.heappush(heap, (dist[w], w))
    return [-1 if d == INF else d for d in dist]


def rand_case(seed, n, m, top, chain):
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    # a long chain, so the cheapest routes run over tens of thousands of links
    links = [[order[i], order[i + 1], rng.randrange(top // 2, top + 1)] for i in range(chain - 1)]
    while len(links) < m:
        if rng.random() < 0.5:  # into data centers off the chain: reachable, but no shortcut
            links.append([order[rng.randrange(n)], order[rng.randrange(chain, n)], rng.randrange(top + 1)])
        else:  # backwards along the chain: no shortcut either
            i, j = sorted((rng.randrange(chain), rng.randrange(chain)))
            links.append([order[j], order[i], rng.randrange(top + 1)])
    rng.shuffle(links)
    return {"n": n, "links": links, "source": order[0]}


def big():
    return rand_case(5, 100_000, 250_000, 1_000_000, 90_000)


def extra():
    return [rand_case(s, 20, 60, 50, 10) for s in range(4)] + [{**big(), "_name": "100k data centers, 250k links"}]


CASES = [
    [4, [[0, 1, 5], [0, 2, 1], [2, 1, 2], [1, 3, 1]], 0],
    [1, [], 0],
    [3, [[0, 1, 0], [1, 2, 0], [0, 2, 7]], 0],
    [3, [[1, 0, 4], [0, 1, 4], [0, 1, 2]], 1],
    [3, [[0, 1, 1000000], [1, 2, 1000000], [2, 0, 1000000]], 2],
]


def cases():
    return [dict(zip(["n", "links", "source"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="cheapest_route", title="Find the cheapest replication routes", difficulty="medium",
                   summary="Dijkstra, priority_queue, long long, adjacency lists", params=["n", "links", "source"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto links = gym::as<std::vector<std::array<int, 3>>>(args[1]);
        auto source = gym::as<int>(args[2]);
        return gym::timed([&] { return solve(n, links, source); });
    });
}
```

### Editorial
The array version of Dijkstra (scan all vertices for the smallest unfinished distance) is O(V²), 10¹⁰ steps for 100 000 data centers; Bellman-Ford is O(V · E) on the long chain. The heap version is O((V + E) log V). Two details decide correctness. Distances are `long long`, because the chain of 90 000 links totals around 7 × 10¹⁰. And a popped entry whose distance no longer matches `dist[v]` is skipped; without that check the algorithm stays correct but can relax the same vertex's links many times, which turns it quadratic on dense graphs. `INF + cost` would overflow, but it never happens: only finished vertices, whose distance is finite, relax their links.

## Order tasks by their dependencies
id: cpp_toposort
minutes: 9
summary: Put tasks in an order in which each one comes after everything it needs, and notice when that is impossible.
concepts: topological sort, Kahn's algorithm, in-degree, cycle detection

**Goal:** find an order for tasks that depend on each other. You need directed graphs and queues.

A release consists of five steps. You can only test what is compiled, and only compile what is fetched. Build tools, package managers and spreadsheets all have to find such an order.

<figure>
<svg viewBox="0 0 560 170" width="560" role="img" aria-label="Fetch comes before compile and docs. Compile comes before test and package. Test comes before package." style="max-width:100%;height:auto">
<defs><marker id="tp-a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="currentColor"/></marker></defs>
<g fill="none" stroke="currentColor" stroke-width="1.5">
<rect x="10" y="64" width="100" height="36" rx="7"/><rect x="160" y="24" width="100" height="36" rx="7"/><rect x="310" y="24" width="100" height="36" rx="7"/><rect x="450" y="94" width="100" height="36" rx="7"/><rect x="160" y="124" width="100" height="36" rx="7"/>
<path marker-end="url(#tp-a)" d="M110 74L158 48"/><path marker-end="url(#tp-a)" d="M110 90L158 134"/><path marker-end="url(#tp-a)" d="M260 42H308"/><path marker-end="url(#tp-a)" d="M240 60L448 108"/><path marker-end="url(#tp-a)" d="M390 60L470 92"/>
</g>
<g font-family="monospace" font-size="14" fill="currentColor" stroke="none" text-anchor="middle">
<text x="60" y="87">0 fetch</text><text x="210" y="47">1 compile</text><text x="360" y="47">2 test</text><text x="500" y="117">3 package</text><text x="210" y="147">4 docs</text>
</g>
</svg>
<figcaption>An arrow leads from a task to each task that needs it.</figcaption>
</figure>

An order in which every arrow points forward is a **topological order**. There can be several: `docs` may come right after `fetch` or at the very end.

### Count what each task is waiting for

The number of arrows that lead **to** a task is its **in-degree**. A task with in-degree 0 isn't waiting for anything, so it can come next. When it is done, every task that needed it waits for one task less.

This is **Kahn's algorithm**. A queue contains the tasks that are ready:

| Done | Still waiting for: compile | test | package | docs | Ready afterwards |
|---|---|---|---|---|---|
| nothing yet | 1 | 1 | 2 | 1 | fetch |
| fetch | 0 | 1 | 2 | 0 | compile, docs |
| compile | | 0 | 1 | 0 | docs, test |
| docs | | 0 | 1 | | test |
| test | | | 0 | | package |
| package | | | | | none |

Each task and each arrow is handled once: O(V + E).

### When no order exists

If `compile` needs `test` and `test` needs `compile`, neither can ever start. Such a circle is a **cycle**. You don't have to look for it: the tasks in a cycle never reach in-degree 0, so they never enter the queue. If the result contains fewer than `n` tasks, there is a cycle.

### Which of the possible orders?

The container for the ready tasks decides:

| Container | Next task |
|---|---|
| `std::queue` | The one that has been ready the longest |
| `std::priority_queue` with `std::greater<int>` | The one with the smallest number |

The second one costs O(log n) for each task. Use it if the result has to be the same for everybody, whatever the order of the input.

### The complete program

```cpp
#include <cassert>
#include <iostream>
#include <queue>
#include <string>
#include <utility>
#include <vector>

// An order in which `before` precedes `after` for each pair, or {} if there is a cycle.
std::vector<int> task_order(int n, const std::vector<std::pair<int, int>>& pairs) {
    std::vector<std::vector<int>> needed_by(n);
    std::vector<int> waits_for(n, 0);
    for (const auto& [before, after] : pairs) {
        needed_by[before].push_back(after);
        ++waits_for[after];
    }

    std::queue<int> ready;
    for (int v = 0; v < n; ++v) {
        if (waits_for[v] == 0) ready.push(v);
    }

    std::vector<int> order;
    while (!ready.empty()) {
        int v = ready.front();
        ready.pop();
        order.push_back(v);
        for (int w : needed_by[v]) {
            --waits_for[w];
            if (waits_for[w] == 0) ready.push(w);
        }
    }
    if (static_cast<int>(order.size()) < n) return {};      // the others wait for each other
    return order;
}

int main() {
    std::vector<std::string> name{"fetch", "compile", "test", "package", "docs"};
    std::vector<std::pair<int, int>> pairs{{0, 1}, {1, 2}, {1, 3}, {2, 3}, {0, 4}};
    std::vector<int> order = task_order(5, pairs);
    assert((order == std::vector<int>{0, 1, 4, 2, 3}));
    assert(task_order(2, {{0, 1}, {1, 0}}).empty());
    for (int v : order) std::cout << name[v] << ' ';
    std::cout << '\n';
}
```

This program prints `fetch compile docs test package`.

### Practice

1. Use a `std::priority_queue` that returns the smallest number first. Which order do you get? (0, 1, 2, 3, 4.) Undo it.
2. Add the pair `{3, 1}`. Which tasks can still be done before everything stops? (`fetch` and `docs`.)
3. In that case, print the tasks that are left over. How do you recognize them? (Their number in `waits_for` is greater than 0.) They are in a cycle or need a task from one.

**Further reading:** [Topological sorting](https://en.wikipedia.org/wiki/Topological_sorting)

## Plan a deploy order
id: deploy_order
difficulty: medium
minutes: 20
concepts: topological sort, Kahn's algorithm, priority_queue, cycle detection

A release tool deploys `n` services, `0` to `n - 1`. Each pair `(a, b)` in `deps` means `a` must be deployed before `b`; pairs may repeat. Return a deploy order that respects every pair and, among all such orders, is the **lexicographically smallest**: at each step deploy the smallest-numbered service whose prerequisites are all done. If the dependencies form a cycle, return an empty vector.

`n = 4`, `deps = {(2, 0), (1, 0), (3, 1)}` gives `{2, 3, 1, 0}`. With `(0, 2)` added there is a cycle and the result is `{}`.

The grader sends 100 000 services and 200 000 dependencies. Rescanning all services for the smallest ready one at each step is too slow.

### Hints
- Kahn's algorithm with in-degrees. Count a repeated pair each time you see it, and decrement once per pair.
- Keep the ready services in a min-heap, `std::priority_queue<int, std::vector<int>, std::greater<int>>`.

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& deps) {
    return {};
}
```

### Solution
```cpp
#include <functional>
#include <queue>
#include <utility>
#include <vector>

std::vector<int> solve(int n, const std::vector<std::pair<int, int>>& deps) {
    std::vector<std::vector<int>> next(n);
    std::vector<int> indegree(n, 0);
    for (auto [a, b] : deps) {
        next[a].push_back(b);
        ++indegree[b];
    }
    std::priority_queue<int, std::vector<int>, std::greater<int>> ready;
    for (int v = 0; v < n; ++v)
        if (indegree[v] == 0) ready.push(v);
    std::vector<int> order;
    order.reserve(n);
    while (!ready.empty()) {
        int v = ready.top();
        ready.pop();
        order.push_back(v);
        for (int w : next[v])
            if (--indegree[w] == 0) ready.push(w);
    }
    if (static_cast<int>(order.size()) != n) return {};
    return order;
}
```

### Files
```python file=problem.py
import heapq
import random

from gymkit.spec import Problem


def reference(n, deps):
    nxt = [[] for _ in range(n)]
    indeg = [0] * n
    for a, b in deps:
        nxt[a].append(b)
        indeg[b] += 1
    ready = [v for v in range(n) if indeg[v] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        v = heapq.heappop(ready)
        order.append(v)
        for w in nxt[v]:
            indeg[w] -= 1
            if indeg[w] == 0:
                heapq.heappush(ready, w)
    return order if len(order) == n else []


def rand_case(seed, n, m, cycle):
    rng = random.Random(seed)
    rank = list(range(n))
    rng.shuffle(rank)  # a hidden valid order
    deps = []
    for _ in range(m):
        i, j = sorted(rng.sample(range(n), 2))
        deps.append([rank[i], rank[j]])
    if cycle:
        deps.append([rank[n - 1], rank[0]])
    rng.shuffle(deps)
    return {"n": n, "deps": deps}


def big(cycle=False):
    return rand_case(7, 100_000, 200_000, cycle)


def extra():
    small = [rand_case(s, 8, 12, s == 3) for s in range(5)]
    return small + [{**big(), "_name": "100k services, 200k dependencies"}]


CASES = [
    [4, [[2, 0], [1, 0], [3, 1]]],
    [4, [[2, 0], [1, 0], [3, 1], [0, 2]]],
    [1, []],
    [3, [[0, 1], [0, 1], [1, 2]]],
    [2, [[1, 1]]],
    [5, []],
]


def cases():
    return [dict(zip(["n", "deps"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="deploy_order", title="Plan a deploy order", difficulty="medium",
                   summary="topological sort, Kahn's algorithm, priority_queue, cycle detection", params=["n", "deps"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto deps = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        return gym::timed([&] { return solve(n, deps); });
    });
}
```

### Editorial
Any topological sort is O(V + E); asking for the smallest order adds a priority: the heap makes it O((V + E) log V). Scanning all services for the smallest ready one at each step is O(V²), 10¹⁰ for this input. A DFS-based topological sort (reverse postorder) is just as fast but doesn't give the smallest order. Repeated pairs are safe as long as they're counted symmetrically: each copy adds one to the in-degree and each copy is decremented once. A self-dependency `(1, 1)` is a cycle of length one: service 1 never becomes ready, so the result is empty.

## Build an answer from smaller answers
id: cpp_dp
minutes: 10
summary: Solve a problem with dynamic programming: define the smaller problems, connect them with a rule and fill a table.
concepts: dynamic programming, recurrences, tables, greedy

**Goal:** solve a problem by solving smaller versions of it first. You need vectors and loops.

A machine gives change with coins of 1, 4 and 5 cents. What is the smallest number of coins for 8 cents?

An obvious method takes the largest coin that fits, again and again. Such a method, which always takes what looks best at the moment, is called **greedy**. Here it takes 5 + 1 + 1 + 1, four coins. But 4 + 4 needs only two. So we have to compare the possibilities without trying every combination.

### Look at the last step

Suppose someone hands you the best solution for 8 cents. Its last coin is a 1, a 4 or a 5. Without that coin, what remains is a best solution for 7, 4 or 3 cents. If you know these three answers, the answer for 8 is one more than the smallest of them:

| Last coin | Remaining amount | Coins for it | Total |
|---|---|---|---|
| 1 | 7 | 3 | 4 |
| 4 | 4 | 1 | **2** |
| 5 | 3 | 3 | 4 |

**Dynamic programming** stores the answers to all smaller problems in a table and calculates each one only once. You make four decisions:

| Decision | Question | Here |
|---|---|---|
| **State** | What does one entry mean? | `best[a]` is the smallest number of coins for `a` cents |
| **Rule** | How does it follow from smaller entries? | `best[a]` = 1 + the smallest `best[a - c]` over all coins `c` |
| **Start** | Which entries are known without the rule? | `best[0]` is 0 |
| **Order** | When is everything the rule reads already there? | From small to large amounts |

If you can write the state down in one precise sentence, the rest usually follows. The filled table:

| `a` | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| `best[a]` | 0 | 1 | 2 | 3 | 1 | 1 | 2 | 3 | 2 |

### Why not simply call the function again?

You can write the rule as a function that calls itself. It is correct, but it calculates the same amounts again and again: the answer for 3 cents is needed for 4, 7 and 8 cents, and each of those is needed several times as well. The number of calls grows exponentially: 30 cents already need more than 250 000 calls. The table needs one step per amount and coin.

### Entries without a solution

With coins of 4 and 6 cents, you can't pay 7. Such entries need a value that is larger than every real answer. `amount + 1` is enough, because no solution needs more than `amount` coins. `INT_MAX` is a trap: the rule adds 1 to it, and the addition overflows.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>

// The smallest number of coins that add up to amount, or -1 if there is none.
int fewest_coins(const std::vector<int>& coins, int amount) {
    const int NONE = amount + 1;                 // larger than every real answer
    std::vector<int> best(amount + 1, NONE);     // best[a]: the fewest coins for a
    best[0] = 0;
    for (int a = 1; a <= amount; ++a) {
        for (int c : coins) {
            if (c <= a) best[a] = std::min(best[a], best[a - c] + 1);
        }
    }
    return best[amount] == NONE ? -1 : best[amount];
}

int main() {
    assert(fewest_coins({1, 4, 5}, 8) == 2);
    assert(fewest_coins({4, 6}, 7) == -1);
    assert(fewest_coins({4, 6}, 0) == 0);
    std::cout << fewest_coins({1, 4, 5}, 8) << ' ' << fewest_coins({1, 4, 5}, 1'000'000) << '\n';
}
```

This program prints `2 200000`.

### Practice

1. Set `NONE` to `INT_MAX` (from `<climits>`) and run the program with `-fsanitize=undefined`. What is reported? (A signed integer overflow, in the call with the coins 4 and 6.) Undo it.
2. For each amount, also store the last coin that was used. Then print the coins for 8 cents. (4 and 4.)
3. Change the question: in how many **ways** can you pay 8 cents if the order of the coins matters? The state is `ways[a]`, and `ways[0]` is 1. (11.)

## Compare two sequences with a table
id: cpp_dp_tables
minutes: 9
summary: Use a table with two dimensions for problems on two sequences, and store only the rows you still need.
concepts: dynamic programming, longest common subsequence, rolling arrays

**Goal:** apply dynamic programming to two sequences at once, with little memory. You need the four decisions from the last lesson.

How similar are the words `form` and `from`? One measure is the longest sequence of characters that occurs in both, in the same order but not necessarily side by side. For these words it has 3 characters, for example `fom`. This is the **longest common subsequence**. Tools that show the differences between two files work in a similar way, with lines instead of characters.

### One entry for two beginnings

A smaller version of the problem compares only the beginnings of the two words. So the state needs two numbers:

| Decision | Here |
|---|---|
| **State** | `len[i][j]` is the answer for the first `i` characters of `a` and the first `j` characters of `b` |
| **Rule** | See below |
| **Start** | Row 0 and column 0 are 0, because one of the beginnings is empty |
| **Order** | Row by row, from left to right |

For the rule, look at the last characters of the two beginnings, `a[i - 1]` and `b[j - 1]`:

| The last characters | Then | Entry |
|---|---|---|
| are equal | use both | `len[i-1][j-1] + 1` |
| differ | at least one of them isn't used, so leave out one or the other | the larger one of `len[i-1][j]` and `len[i][j-1]` |

The table for `form` (rows) and `from` (columns):

| | – | f | r | o | m |
|---|---|---|---|---|---|
| **–** | 0 | 0 | 0 | 0 | 0 |
| **f** | 0 | 1 | 1 | 1 | 1 |
| **o** | 0 | 1 | 1 | 2 | 2 |
| **r** | 0 | 1 | 2 | 2 | 2 |
| **m** | 0 | 1 | 2 | 2 | **3** |

The answer is in the last entry. The indexes are the most common source of mistakes: row `i` belongs to the character `a[i - 1]`, because row 0 stands for the empty beginning.

### Two rows are enough

The rule reads only the current row and the one before it. So store two rows and exchange them after each row. `std::swap` of two vectors exchanges only their pointers, not the elements.

For two sequences of 10 000 elements, the full table of `int` values takes 400 MB. Two rows take 80 KB. The price: you get the length, but you can no longer walk back through the table to find **which** characters belong to the result.

The time stays the same: one step for each entry, O(n · m).

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

// The length of the longest common subsequence.
int common_length(const std::string& a, const std::string& b) {
    std::vector<int> above(b.size() + 1, 0);        // row i - 1
    std::vector<int> row(b.size() + 1, 0);          // row i
    for (std::size_t i = 1; i <= a.size(); ++i) {
        for (std::size_t j = 1; j <= b.size(); ++j) {
            if (a[i - 1] == b[j - 1]) {
                row[j] = above[j - 1] + 1;
            } else {
                row[j] = std::max(above[j], row[j - 1]);
            }
        }
        std::swap(above, row);                      // the finished row is now above
    }
    return above[b.size()];
}

int main() {
    assert(common_length("form", "from") == 3);
    assert(common_length("", "from") == 0);
    assert(common_length("abc", "xyz") == 0);
    std::cout << common_length("form", "from") << ' ' << common_length("timeout", "time_out") << '\n';
}
```

This program prints `3 7`.

### Practice

1. Remove the call of `std::swap`. What does the function return now? (Always 0: `above` never changes.) Undo it.
2. The memory depends on the length of `b`. Call the function so that the shorter string is always `b`. Does the result change? (No, the question is symmetric.)
3. Store the full table. Then start in the last entry and walk back to print the common characters: step diagonally if they are equal, otherwise towards the larger neighbour.

**Further reading:** [Longest common subsequence](https://en.wikipedia.org/wiki/Longest_common_subsequence)

## Price a config diff
id: diff_cost
difficulty: medium
minutes: 22
concepts: dynamic programming, edit distance, rolling arrays, std::string

A config review tool estimates how much changed between two versions of a file, line by line. Turning the lines `a` into the lines `b` can insert a line (cost `ins`), delete a line (cost `del`) or replace one line with another (cost `sub`); keeping an identical line is free. Return the minimum total cost. All costs are between 0 and 1000.

`a = {"port=80", "debug=1", "user=web"}`, `b = {"port=8080", "user=web"}` with `ins = 1, del = 1, sub = 1` gives 2 (replace the first line, delete the second). With `sub = 5` it gives 3 (delete two lines, insert one).

The grader sends files of up to 3 000 lines each. Trying alignments recursively without remembering results never finishes.

### Hints
- `cost[i][j]` is the cheapest way to turn the first `i` lines of `a` into the first `j` lines of `b`. Row 0 is `j * ins`, column 0 is `i * del`.
- `cost[i][j]` is the minimum of `cost[i-1][j] + del`, `cost[i][j-1] + ins`, and `cost[i-1][j-1] + (a[i-1] == b[j-1] ? 0 : sub)`. Keep two rows.

### Starter
```cpp
#include <string>
#include <vector>

long long solve(const std::vector<std::string>& a, const std::vector<std::string>& b, int ins, int del, int sub) {
    return 0;
}
```

### Solution
```cpp
#include <algorithm>
#include <string>
#include <vector>

long long solve(const std::vector<std::string>& a, const std::vector<std::string>& b, int ins, int del, int sub) {
    std::vector<long long> prev(b.size() + 1), cur(b.size() + 1);
    for (std::size_t j = 0; j <= b.size(); ++j) prev[j] = static_cast<long long>(j) * ins;
    for (std::size_t i = 1; i <= a.size(); ++i) {
        cur[0] = static_cast<long long>(i) * del;
        for (std::size_t j = 1; j <= b.size(); ++j) {
            long long keep = prev[j - 1] + (a[i - 1] == b[j - 1] ? 0 : sub);
            cur[j] = std::min({prev[j] + del, cur[j - 1] + ins, keep});
        }
        std::swap(prev, cur);
    }
    return prev[b.size()];
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(a, b, ins, dele, sub):
    prev = [j * ins for j in range(len(b) + 1)]
    for i in range(1, len(a) + 1):
        cur = [i * dele] + [0] * len(b)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            keep = prev[j - 1] + (0 if ai == b[j - 1] else sub)
            cur[j] = min(prev[j] + dele, cur[j - 1] + ins, keep)
        prev = cur
    return prev[len(b)]


def edited(seed, n, vocab):
    rng = random.Random(seed)
    a = [f"key{rng.randrange(vocab)}={rng.randrange(4)}" for _ in range(n)]
    b = []
    for line in a:
        r = rng.random()
        if r < 0.1:
            continue
        if r < 0.2:
            b.append(f"key{rng.randrange(vocab)}={rng.randrange(4)}")
        else:
            b.append(line)
        if rng.random() < 0.1:
            b.append(f"new{rng.randrange(vocab)}=1")
    return a, b


def case(seed, n, vocab, costs):
    a, b = edited(seed, n, vocab)
    return {"a": a, "b": b, "ins": costs[0], "dele": costs[1], "sub": costs[2]}


def big():
    return case(1, 3000, 50, (3, 2, 4))


def extra():
    return [case(s, 12, 4, c) for s, c in enumerate([(1, 1, 1), (1, 1, 5), (3, 0, 2), (0, 7, 7)])] + [
        {**big(), "_name": "3 000 lines"}]


CASES = [
    [["port=80", "debug=1", "user=web"], ["port=8080", "user=web"], 1, 1, 1],
    [["port=80", "debug=1", "user=web"], ["port=8080", "user=web"], 1, 1, 5],
    [[], ["a", "b"], 4, 1, 1],
    [["a", "b"], [], 4, 1, 1],
    [[], [], 1, 1, 1],
    [["x"] * 5, ["x"] * 5, 1000, 1000, 1000],
]


def cases():
    return [dict(zip(["a", "b", "ins", "dele", "sub"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="diff_cost", title="Price a config diff", difficulty="medium",
                   summary="dynamic programming, edit distance, rolling arrays, std::string",
                   params=["a", "b", "ins", "dele", "sub"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto a = gym::as<std::vector<std::string>>(args[0]);
        auto b = gym::as<std::vector<std::string>>(args[1]);
        auto ins = gym::as<int>(args[2]);
        auto del = gym::as<int>(args[3]);
        auto sub = gym::as<int>(args[4]);
        return gym::timed([&] { return solve(a, b, ins, del, sub); });
    });
}
```

### Editorial
This is edit distance with weighted operations, O(n·m) time: 9 million cells for two 3 000-line files. Two rows keep memory at O(m); the full table of `long long` would be 72 MB. Comparing lines costs up to their length, so in a real diff tool you hash each distinct line to an integer first, and then compare integers. The weights matter: when `sub > ins + del`, a replacement is never used, because deleting and inserting is cheaper, and the recurrence finds that without a special case. Tools like `git diff` use Myers' algorithm instead, which is O((n + m)·D) for D differences, much faster when the files are mostly the same.

## Search for the answer itself
id: cpp_answer_search
minutes: 9
summary: If you can check quickly whether a value is enough, find the smallest one that is with binary search.
concepts: binary search, monotone predicates, greedy checks, overflow

**Goal:** turn "what is the smallest value?" into a few questions of the form "is this value enough?". You need binary search from chapter 8.

Four files of 300, 900, 120 and 40 MB have to be downloaded one after the other within 14 seconds. Each file takes a whole number of seconds, rounded up. What is the lowest rate that is fast enough?

It is hard to calculate the rate directly because of the rounding. But for a given rate, the check is easy: add up the seconds.

| Rate in MB/s | Seconds for the files | Total | Within 14 seconds? |
|---|---|---|---|
| 50 | 6 + 18 + 3 + 1 | 28 | no |
| 100 | 3 + 9 + 2 + 1 | 15 | no |
| 112 | 3 + 9 + 2 + 1 | 15 | no |
| 113 | 3 + 8 + 2 + 1 | 14 | **yes** |
| 200 | 2 + 5 + 1 + 1 | 9 | yes |

A higher rate never takes longer. So the answers are "no" up to some rate and "yes" from there on. A condition that changes only once like this is **monotone**, and binary search finds the place where it changes. You search neither an array nor the files, but the **possible answers**.

### Keep one value on each side

Store two values with a fixed meaning:

| Variable | Meaning | At the start |
|---|---|---|
| `low` | is **not** enough | 0, because nothing arrives |
| `high` | is enough | 900, because each file then takes one second |

Check the value in the middle and move the side that it belongs to. When the two are neighbours, `high` is the smallest value that is enough.

Choose the start values so that their meaning is true for certain. If you aren't sure about `high`, take a larger value: each doubling costs only one more step. Even a range of 10¹² needs only 40 checks.

### Three details

| Detail | Reason |
|---|---|
| `low + (high - low) / 2` | `low + high` can overflow |
| `(size + rate - 1) / rate` | Rounds up, because the division of integers rounds down |
| Return as soon as the total is too large | It is faster, and the sum can't grow until it overflows |

The check is usually greedy: go through the elements in order and count what is needed. Most of the thinking goes into this check. The search around it is always the same.

### The complete program

```cpp
#include <algorithm>
#include <cassert>
#include <iostream>
#include <vector>

// Are all files downloaded within the limit at this rate?
bool fast_enough(const std::vector<long long>& files, long long rate, long long limit) {
    long long seconds = 0;
    for (long long size : files) {
        seconds += (size + rate - 1) / rate;        // rounded up
        if (seconds > limit) return false;
    }
    return true;
}

// The lowest rate that is fast enough. Requires at least one second per file.
long long lowest_rate(const std::vector<long long>& files, long long limit) {
    assert(!files.empty() && limit >= static_cast<long long>(files.size()));
    long long low = 0;                                             // not enough
    long long high = *std::max_element(files.begin(), files.end());    // enough
    while (high - low > 1) {
        long long middle = low + (high - low) / 2;
        if (fast_enough(files, middle, limit)) {
            high = middle;
        } else {
            low = middle;
        }
    }
    return high;
}

int main() {
    std::vector<long long> files{300, 900, 120, 40};
    assert(!fast_enough(files, 112, 14));
    assert(fast_enough(files, 113, 14));
    assert(lowest_rate(files, 4) == 900);
    assert(lowest_rate({5}, 10) == 1);
    std::cout << lowest_rate(files, 14) << '\n';
}
```

This program prints `113`.

### Practice

1. Print `low` and `high` in the loop. How many checks does it take? (9, instead of 113 if you try one rate after the other.)
2. Round down instead of up in `fast_enough`. Which assertion fails first? (The one for 112.) Undo it.
3. Find the largest whole number whose square is at most `n`. Now `low` is the side that is fine. Compare `middle <= n / middle`, because `middle * middle` can overflow.

**Further reading:** [`std::partition_point`](https://en.cppreference.com/w/cpp/algorithm/partition_point) does the same search on a range.

## Split a model into pipeline stages
id: split_shards
difficulty: hard
minutes: 25
concepts: binary search on the answer, greedy, prefix sums, long long

Pipeline parallelism splits a model's layers, in order, into at most `k` contiguous stages, one per GPU. A stage's load is the sum of its layers' costs, and the slowest stage sets the speed of the whole pipeline. Given `costs` (each between 1 and 10⁹) and `k ≥ 1`, return the smallest possible load of the most loaded stage. Every stage holds at least one layer, but you may use fewer than `k` stages.

`costs = {4, 2, 7, 3, 5}`, `k = 3` gives 8: `{4, 2} {7} {3, 5}`. With `k = 1` it gives 21.

The grader sends 300 000 layers with `k` from 1 to the number of layers. A dynamic program over (layer, stage) is too slow.

### Hints
- For a candidate load `L`: walk the layers greedily, starting a new stage when the next layer would push the current stage over `L`. `L` works if that uses at most `k` stages.
- The answer lies between the largest single cost and the total. Binary search it with `long long`.

### Starter
```cpp
#include <vector>

long long solve(const std::vector<long long>& costs, int k) {
    return 0;
}
```

### Solution
```cpp
#include <algorithm>
#include <numeric>
#include <vector>

long long solve(const std::vector<long long>& costs, int k) {
    auto stages_needed = [&](long long limit) {
        long long stages = 1, load = 0;
        for (long long c : costs) {
            if (load + c > limit) {
                ++stages;
                load = 0;
            }
            load += c;
        }
        return stages;
    };
    long long lo = *std::max_element(costs.begin(), costs.end()) - 1;   // fails: a layer doesn't fit
    long long hi = std::accumulate(costs.begin(), costs.end(), 0LL);    // one stage: always fits
    while (hi - lo > 1) {
        long long mid = lo + (hi - lo) / 2;
        if (stages_needed(mid) <= k) hi = mid;
        else lo = mid;
    }
    return hi;
}
```

### Files
```python file=problem.py
import bisect
import itertools
import random

from gymkit.spec import Problem


def reference(costs, k):
    prefix = [0] + list(itertools.accumulate(costs))
    n = len(costs)

    def stages(limit):
        used, i = 0, 0
        while i < n:
            # the furthest j with prefix[j] - prefix[i] <= limit
            i = bisect.bisect_right(prefix, prefix[i] + limit) - 1
            used += 1
            if used > k:
                return used
        return used

    lo, hi = max(costs) - 1, prefix[-1]
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if stages(mid) <= k:
            hi = mid
        else:
            lo = mid
    return hi


def rand_case(seed, n, k, top):
    rng = random.Random(seed)
    return {"costs": [rng.randrange(1, top + 1) for _ in range(n)], "k": k}


def big():
    return rand_case(2, 300_000, 1000, 1_000_000_000)


def extra():
    rng = random.Random(4)
    small = [rand_case(s, n, rng.randrange(1, n + 1), 20) for s, n in enumerate([1, 2, 5, 9, 14])]
    return small + [{**big(), "_name": "300k layers"}]


CASES = [
    [[4, 2, 7, 3, 5], 3],
    [[4, 2, 7, 3, 5], 1],
    [[4, 2, 7, 3, 5], 5],
    [[4, 2, 7, 3, 5], 9],
    [[1000000000, 1000000000, 1000000000], 1],
    [[5, 5, 5, 5], 2],
]


def cases():
    return [dict(zip(["costs", "k"], c)) for c in CASES] + extra()


def build():
    return Problem(slug="split_shards", title="Split a model into pipeline stages", difficulty="hard",
                   summary="binary search on the answer, greedy, prefix sums, long long", params=["costs", "k"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto costs = gym::as<std::vector<long long>>(args[0]);
        auto k = gym::as<int>(args[1]);
        return gym::timed([&] { return solve(costs, k); });
    });
}
```

### Editorial
The check "can every stage stay at or below `L`?" is monotone in `L`, and greedy is optimal for it: closing a stage later never hurts the stages after it. So the answer is the first `L` that passes, found with about 49 greedy passes over 300 000 layers (the range is up to 3 × 10¹⁴). The DP over (layers, stages) is O(n² k) and hopeless here. The lower bound is one below the largest cost, since no stage can hold less than its biggest layer, and the upper bound, the total, needs `long long`. For huge `k` the greedy passes are still fine; a faster check jumps with binary search over prefix sums, O(k log n) per pass.

## Search a text without going back
id: cpp_string_search
minutes: 12
summary: Find a pattern in a long text in linear time by using what a partial match has already told you.
concepts: string matching, prefix function, KMP, borders, linear time

**Goal:** search a text so that the time doesn't depend on how repetitive it is. You need strings and vectors.

The simple method tries each position of the text and compares until a character differs. In ordinary text that happens almost immediately. In repetitive data it doesn't. Take a million `a` characters and a pattern of 999 `a` characters followed by a `b`: at each position, all 1000 characters are compared before the last one differs. That is about a billion comparisons. The common implementations of `std::string::find` have the same worst case.

### A partial match tells you something

Search for `abcabd`. Five characters match, and the sixth one doesn't:

```text
text       a b c a b c a b d
pattern    a b c a b d            c and d differ
next             a b c a b d      a b is known to match
```

You have just read `abcab` in the text, so you know these characters without looking again. Moving the pattern by one or two positions can't work. Moving it by three can, because `abcab` **ends** with `ab` and the pattern **begins** with `ab`. The comparison continues at the same `c` in the text.

So this is the question: which is the longest beginning of the pattern that is also the end of the part that matched? It is called the **border**. The border must be shorter than the part itself. It depends only on the pattern, so you can calculate it for every part before the search:

| `i` | Matched part | Longest border | `border[i]` |
|---|---|---|---|
| 0 | `a` | none | 0 |
| 1 | `ab` | none | 0 |
| 2 | `abc` | none | 0 |
| 3 | `abca` | `a` | 1 |
| 4 | `abcab` | `ab` | 2 |
| 5 | `abcabd` | none | 0 |

`border[i]` belongs to the part that ends **at** index `i`, so a part with `k` characters has the border `border[k - 1]`.

### Search with the table

This method is the **Knuth-Morris-Pratt algorithm** (KMP). Go through the text once. `k` is the number of characters of the pattern that match at the moment.

| Situation | What to do |
|---|---|
| The next character fits | Increase `k` |
| It doesn't fit and `k > 0` | Set `k` to `border[k - 1]` and compare the same character again |
| It doesn't fit and `k` is 0 | Go to the next character |
| `k` is the length of the pattern | You have found a match. Continue with `border[k - 1]`, because matches can overlap |

The position in the text never moves back. `k` grows by at most 1 for each character, and each fallback makes it smaller. So there can't be more fallbacks than characters: the search takes O(n) steps.

### Calculate the borders

The table is calculated with the same idea: search for the pattern in itself, starting at index 1. If the next character extends the current border, it becomes longer by 1. Otherwise, try the next shorter border, which is the border of the border.

A border also shows whether a string repeats itself. `gpugpugpu` has the border `gpugpu` of length 6. The difference is 3, the length of the part that repeats.

### The complete program

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <string>
#include <vector>

// border[i]: the length of the longest border of the first i + 1 characters
std::vector<std::size_t> borders(const std::string& p) {
    std::vector<std::size_t> border(p.size(), 0);
    std::size_t k = 0;                          // the current border
    for (std::size_t i = 1; i < p.size(); ++i) {
        while (k > 0 && p[i] != p[k]) {
            k = border[k - 1];                  // try the next shorter one
        }
        if (p[i] == p[k]) ++k;
        border[i] = k;
    }
    return border;
}

int main() {
    assert((borders("abcabd") == std::vector<std::size_t>{0, 0, 0, 1, 2, 0}));
    assert((borders("aaaa") == std::vector<std::size_t>{0, 1, 2, 3}));

    std::string s = "gpugpugpu";
    std::size_t part = s.size() - borders(s).back();
    assert(s.size() % part == 0);
    std::cout << s.substr(0, part) << " x " << s.size() / part << '\n';
}
```

This program prints `gpu x 3`.

### Practice

1. Write down the borders of `aabaaab`, then check them. (0, 1, 0, 1, 2, 2, 3.)
2. Replace `while` with `if`. The assertions still hold, but `aaab` now gives a wrong table. Why? (The last entry is 1 instead of 0, because one fallback isn't enough there.) Undo it.
3. Use `gpugpugp`. Which assertion fails, and why? (`part` is 3, but the last repetition isn't complete.)

**Further reading:** [Prefix function](https://cp-algorithms.com/string/prefix-function.html), [searchers in the standard library](https://en.cppreference.com/w/cpp/utility/functional/boyer_moore_searcher)

## Find every match in a log
id: find_all
difficulty: hard
minutes: 22
concepts: string matching, KMP, prefix function, overlapping matches

A log scanner reports every place a byte pattern occurs. Write `std::vector<std::size_t> find_all(const std::string& text, const std::string& pattern)` that returns the start index of every occurrence, in increasing order. Occurrences may overlap: `"aa"` occurs in `"aaaa"` at 0, 1 and 2. The pattern has at least one character and may be longer than the text.

Text and pattern have up to 2 000 000 characters. The hidden cases include long runs of one character with a pattern that differs only at its end, so restarting the comparison at every position, or calling `text.find` in a loop, does not finish.

### Hints
- Build `border` for the pattern, as in the lesson.
- Scan the text once with `k`, the number of pattern characters matched so far: fall back while `text[i] != pattern[k]`, then extend by one if they are equal.
- When `k == pattern.size()`, a match ends at `i`. Record `i + 1 - k` and set `k = border[k - 1]`, so `pattern[k]` stays in range.

### Starter
```cpp
#include <cstddef>
#include <string>
#include <vector>

std::vector<std::size_t> find_all(const std::string& text, const std::string& pattern) {
    return {};
}
```

### Solution
```cpp
#include <cstddef>
#include <string>
#include <vector>

std::vector<std::size_t> find_all(const std::string& text, const std::string& pattern) {
    const std::size_t m = pattern.size();
    std::vector<std::size_t> border(m, 0);
    for (std::size_t i = 1, k = 0; i < m; ++i) {
        while (k > 0 && pattern[i] != pattern[k]) k = border[k - 1];
        if (pattern[i] == pattern[k]) ++k;
        border[i] = k;
    }
    std::vector<std::size_t> found;
    for (std::size_t i = 0, k = 0; i < text.size(); ++i) {
        while (k > 0 && text[i] != pattern[k]) k = border[k - 1];
        if (text[i] == pattern[k]) ++k;
        if (k == m) {
            found.push_back(i + 1 - m);
            k = border[k - 1];                 // keep the longest border: matches may overlap
        }
    }
    return found;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

# Each run is [string, times]: the long inputs are written as repeats, and only the harness expands them.


def reference(text, pattern):
    t, p = ("".join(s * n for s, n in runs) for runs in (text, pattern))
    m = len(p)
    border, k = [0] * m, 0
    for i in range(1, m):
        while k and p[i] != p[k]:
            k = border[k - 1]
        k += p[i] == p[k]
        border[i] = k
    out, k = [], 0
    for i, c in enumerate(t):
        while k and c != p[k]:
            k = border[k - 1]
        k += c == p[k]
        if k == m:
            out.append(i + 1 - m)
            k = border[k - 1]
    return [len(out), out[:1000], out[-3:]]


CASES = [
    ["aaaa", "aa"],
    ["GET /a GET /b", "GET"],
    ["abc", "abcd"],
    ["", "x"],
    ["ababcababab", "abab"],
    ["aabaaabaaac", "aabaaac"],
    ["xyz", "z"],
    ["mississippi", "issi"],
]


def cases():
    rng = random.Random(3)
    out = [{"text": [[t, 1]], "pattern": [[p, 1]]} for t, p in CASES]
    for _ in range(20):
        out.append({"text": [["".join(rng.choice("ab") for _ in range(200)), 1]],
                    "pattern": [["".join(rng.choice("ab") for _ in range(rng.randint(1, 6))), 1]]})
    return out + [
        {"text": [["a", 2_000_000]], "pattern": [["a", 1_000_000], ["b", 1]], "_name": "2M equal characters, no match"},
        {"text": [["a", 2_000_000]], "pattern": [["a", 1_000_000]], "_name": "a match at every position"},
        {"text": [["ab", 1_000_000]], "pattern": [["ab", 400_000], ["b", 1]], "_name": "2M alternating characters"},
    ]


def big(seed=0):
    return {"text": [["a" * 63 + "b", 31_250]], "pattern": [["a" * 63 + "b", 1000], ["a", 40]]}


def build():
    return Problem(slug="find_all", title="Find every match in a log", difficulty="hard",
                   summary="string matching, KMP, prefix function, overlapping matches", params=["text", "pattern"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

std::string joined(const gym::Json& runs) {
    std::string out;
    for (const auto& [piece, times] : gym::as<std::vector<std::pair<std::string, long long>>>(runs))
        for (long long i = 0; i < times; ++i) out += piece;
    return out;
}

int main() {
    return gym::serve([](const gym::Json& args) {
        const std::string text = joined(args[0]), pattern = joined(args[1]);
        std::vector<std::size_t> found;
        auto result = gym::timed([&] { found = find_all(text, pattern); return 0; });
        std::vector<std::size_t> head(found.begin(), found.begin() + std::min<std::size_t>(found.size(), 1000));
        std::vector<std::size_t> tail(found.end() - std::min<std::size_t>(found.size(), 3), found.end());
        result.json = "[" + gym::dump(found.size()) + "," + gym::dump(head) + "," + gym::dump(tail) + "]";
        return result;
    });
}
```

### Editorial
KMP reads each text character once and never moves back, so the search is O(n + m) whatever the data looks like. The naive loop, and `text.find(pattern, pos)` in a loop, compare up to a million characters at each of a million positions in the first big case: 10¹² steps.

Two details decide correctness. After a full match, continue from `border[m - 1]`, not from 0, or overlapping matches are lost (`"aa"` in `"aaaa"`). And that fallback has to happen before the next character is read, because `pattern[m]` would be out of range.

An equivalent route is the Z-function of `pattern + separator + text`, which needs a separator that occurs in neither. A rolling hash (Rabin-Karp) is also linear on average, but equal hashes must be verified, and verifying a million overlapping matches is quadratic again. For everyday searches on ordinary text, `std::string::find` or `std::boyer_moore_searcher` is faster than KMP, because it skips ahead on early mismatches.

## Chapter 10 review
id: cpp_advanced_review
minutes: 6
summary: How to recognize which technique fits a problem, and how to combine two of them.
concepts: review, choosing an algorithm

**Goal:** choose a technique from the wording of a problem. The next lab needs more than one of them.

### What does the problem ask for?

| Wording | Try | Cost |
|---|---|---|
| The cheapest path, costs are not negative | Dijkstra's algorithm | O((V + E) log V) |
| The path with the fewest steps | Breadth-first search (chapter 9) | O(V + E) |
| An order in which everything comes after what it needs | Topological order | O(V + E) |
| The best of many combinations, built step by step | Dynamic programming | Number of entries × work for each |
| The smallest value that is enough, or the largest one that still works | Binary search on the answer | Number of checks × cost of one check |
| All places where a pattern occurs | KMP | O(n + m) |

### Common mistakes

| Symptom | Likely cause |
|---|---|
| Dijkstra visits vertices in a strange order | The vertex comes first in the pair, or `std::greater` is missing |
| Wrong results only for large inputs | A sum of costs in an `int` |
| Tasks are missing from the order | There is a cycle, and nobody checked the size of the result |
| Table entries are read before they are filled | The order of the loops doesn't fit the rule |
| Binary search never ends | `low` or `high` is set to a value that doesn't shrink the range |
| Overlapping matches are missing | `k` was set to 0 after a match |

### Every table needs an order

In dynamic programming, each entry must be calculated after the entries it reads. For amounts, this order is obvious: from small to large. If the entries belong to the vertices of a graph, there is no such natural order. You have to calculate one first.

It can also help to calculate two tables, for example one for what comes **before** an element and one for what comes **after** it. The second one is often the first one with the direction reversed.

## Find the tasks that must not be late
id: critical_tasks
difficulty: hard
minutes: 35
summary: In a project whose tasks run in parallel, find each task that delays the end if it takes longer.
concepts: mixed practice

A project has `n` tasks, numbered from 0 to `n - 1`. Task `i` takes `minutes[i]`, which is between 1 and 10⁹. Each pair `(a, b)` in `deps` means that task `b` can only start when task `a` is finished. Pairs may repeat. Tasks that don't wait for each other can run at the same time, any number of them, and each task starts as early as possible.

A task is **critical** if the whole project ends later as soon as this one task takes a minute longer. Return the numbers of all critical tasks in increasing order. If the dependencies contain a cycle, return an empty vector.

With `minutes = {3, 2, 4, 1, 6}` and the pairs `(0, 1)`, `(0, 2)`, `(1, 3)`, `(2, 3)`:

| Task | Waits for | Runs from – to | One minute longer? |
|---|---|---|---|
| 0 | – | 0 – 3 | The project ends at 9 |
| 1 | 0 | 3 – 5 | Task 3 still has to wait for task 2 |
| 2 | 0 | 3 – 7 | The project ends at 9 |
| 3 | 1, 2 | 7 – 8 | The project ends at 9 |
| 4 | – | 0 – 6 | It ends at 7, before the project does |

The project ends after 8 minutes, and the result is `{0, 2, 3}`.

There can be 100 000 tasks and 200 000 pairs, and a single chain can contain all tasks. Calculating the end of the project again for each task is too slow.

### Hints
- When does a task finish if you know when all the tasks it waits for finish? In which order can you calculate this?
- The end of the project tells you nothing about a single task yet. How much time do you need **after** a task, for the longest chain that starts behind it?
- A task is critical if the time before it, its own time and the time after it add up to the length of the project.

### Starter
```cpp
#include <utility>
#include <vector>

std::vector<int> solve(const std::vector<int>& minutes, const std::vector<std::pair<int, int>>& deps) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <cstddef>
#include <utility>
#include <vector>

std::vector<int> solve(const std::vector<int>& minutes, const std::vector<std::pair<int, int>>& deps) {
    const std::size_t n = minutes.size();
    std::vector<std::vector<int>> needed_by(n);
    std::vector<int> waits_for(n, 0);
    for (const auto& [a, b] : deps) {
        needed_by[a].push_back(b);
        ++waits_for[b];
    }

    // An order in which each task comes after the ones it waits for. The vector is also the queue.
    std::vector<int> order;
    order.reserve(n);
    for (std::size_t v = 0; v < n; ++v) {
        if (waits_for[v] == 0) order.push_back(static_cast<int>(v));
    }
    for (std::size_t i = 0; i < order.size(); ++i) {
        for (int w : needed_by[order[i]]) {
            if (--waits_for[w] == 0) order.push_back(w);
        }
    }
    if (order.size() < n) return {};

    std::vector<long long> before(n, 0);        // the longest chain that ends before the task starts
    long long length = 0;
    for (int v : order) {
        const long long finish = before[v] + minutes[v];
        length = std::max(length, finish);
        for (int w : needed_by[v]) before[w] = std::max(before[w], finish);
    }

    std::vector<long long> after(n, 0);         // the longest chain that starts when the task finishes
    for (std::size_t i = n; i-- > 0;) {
        const int v = order[i];
        for (int w : needed_by[v]) after[v] = std::max(after[v], minutes[w] + after[w]);
    }

    std::vector<int> critical;
    for (std::size_t v = 0; v < n; ++v) {
        if (before[v] + minutes[v] + after[v] == length) critical.push_back(static_cast<int>(v));
    }
    return critical;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(minutes, deps):
    n = len(minutes)
    needed_by, waits_for = [[] for _ in range(n)], [0] * n
    for a, b in deps:
        needed_by[a].append(b)
        waits_for[b] += 1
    order = [v for v in range(n) if waits_for[v] == 0]
    for v in order:
        for w in needed_by[v]:
            waits_for[w] -= 1
            if waits_for[w] == 0:
                order.append(w)
    if len(order) < n:
        return []
    start, rest = [0] * n, list(minutes)
    for v in order:
        for w in needed_by[v]:
            start[w] = max(start[w], start[v] + minutes[v])
    for v in reversed(order):
        rest[v] += max((rest[w] for w in needed_by[v]), default=0)
    length = max(rest)
    return [v for v in range(n) if start[v] + rest[v] == length]


CASES = [
    [[3, 2, 4, 1, 6], [[0, 1], [0, 2], [1, 3], [2, 3]]],
    [[5], []],
    [[5, 5, 4], []],
    [[1, 1], [[0, 1], [1, 0]]],
    [[9, 1, 1], [[1, 2], [2, 1]]],
    [[2], [[0, 0]]],
    [[1, 2, 3, 4], [[3, 2], [2, 1], [1, 0]]],
    [[1, 2, 2, 1], [[0, 1], [0, 2], [1, 3], [2, 3], [0, 1]]],
    [[10**9] * 5, [[0, 1], [1, 2], [2, 3], [3, 4]]],
    [[1, 10, 1, 1], [[0, 1], [0, 2], [2, 3]]],
]


def generated(rng, n, m, longest):
    names = rng.sample(range(n), n)
    deps = [sorted(rng.sample(range(n), 2)) for _ in range(m)] if n > 1 else []
    return {"minutes": [rng.randint(1, longest) for _ in range(n)], "deps": [[names[a], names[b]] for a, b in deps]}


def big(seed=0):
    rng = random.Random(seed)
    n = 100_000
    names = rng.sample(range(n), n)
    deps = [[i, i + 1] for i in range(n - 1)]
    for _ in range(n):
        a = rng.randrange(n - 60)
        deps.append([a, a + rng.randint(1, 50)])
    rng.shuffle(deps)
    return {"minutes": [rng.randint(1, 10**9) for _ in range(n)], "deps": [[names[a], names[b]] for a, b in deps]}


def wide(seed=0):
    # a short chain decides, and most tasks have some time to spare
    rng = random.Random(seed)
    n = 100_000
    deps = [[rng.randrange(n // 2), rng.randrange(n // 2, n)] for _ in range(2 * n)]
    return {"minutes": [rng.randint(1, 1000) for _ in range(n)], "deps": deps}


def cases():
    rng = random.Random(10)
    out = [{"minutes": minutes, "deps": deps} for minutes, deps in CASES]
    for _ in range(25):
        n = rng.randrange(1, 12)
        out.append(generated(rng, n, rng.randrange(2 * n), 4))
    return out + [{**wide(1), "_name": "100 000 tasks, short chains"}, {**big(1), "_name": "one chain of 100 000 tasks"}]


def build():
    return Problem(slug='critical_tasks', title='Find the tasks that must not be late', difficulty='hard', summary='mixed practice',
                   params=['minutes', 'deps'], reference=reference, functional_cases=cases,
                   performance_case=big, time_limit_ms={"cpp": 300})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto minutes = gym::as<std::vector<int>>(args[0]);
        auto deps = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        return gym::timed([&] { return solve(minutes, deps); });
    });
}
```

### Editorial
This lab combines two techniques. The start of a task depends on the tasks before it, so the start times are a table for dynamic programming whose entries belong to the vertices of a graph. A topological order says in which order to fill it, and it also reveals a cycle.

One table isn't enough. `before[v]` is the length of the longest chain that has to finish before `v` starts. `after[v]` is the length of the longest chain that can only start when `v` is finished. For `after`, go through the same order backwards.

The longest chain that contains `v` takes `before[v] + minutes[v] + after[v]`. If this is the length of the whole project, one more minute makes the project longer. If it is less, the difference is the time by which the task can be late without any effect.

Several chains can have the same, largest length. Then their tasks are all critical, because a delay in any one of these chains is enough to delay the end.

A recursive solution that follows the pairs is correct too, but a chain of 100 000 tasks means 100 000 nested calls, which can exceed the stack. In project planning, this method is known as the **critical path method**.

# 11 · Ownership, RAII and move semantics
Who owns each object, when it dies, and what a move leaves behind.

## Where references dangle
id: cpp_lifetimes
minutes: 9
summary: Parameter passing, and four ways a reference outlives its object.
concepts: references, lifetimes, iterator invalidation, lambdas

```cpp
#include <cassert>
#include <functional>
#include <iostream>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

struct Order {
    int id, qty;
};

class Session {
public:
    explicit Session(std::string user) : user_(std::move(user)) {}   // one copy or one move, never two
    const std::string& user() const { return user_; }                // refers to a member: fine while *this lives

private:
    std::string user_;
};

std::string make_symbol() { return "ACME"; }

std::function<int()> counter() {
    int n = 0;
    return [n]() mutable { return ++n; };        // by value: [&n] would refer to a dead local
}

int main() {
    std::string symbol = make_symbol();          // keep the owner; std::string_view v = make_symbol() dangles

    std::vector<Order> book = {{101, 5}, {102, 3}};
    std::size_t best = 0;                        // an index survives reallocation, `Order& best` doesn't
    book.reserve(book.capacity() + 1);           // always moves the elements to a new block
    book[best].qty -= 1;
    assert(book[0].qty == 4);

    auto next = counter();
    next();
    std::cout << Session("ana").user() << ' ' << symbol << ' ' << next() << '\n';
}
```

The program prints `ana ACME 2`.

Pass cheap types (`int`, `double`, small structs, `std::string_view`, `std::span`) by value. Pass large types you only read by `const T&`. Pass by value and `std::move` when the function keeps its own copy, as `Session` does.

A reference or pointer never extends the life of what it refers to (the one exception, a `const T&` bound directly to a temporary, applies only to that local). `Session("ana").user()` is safe above only because the temporary lives until the end of the full statement. The four common ways to dangle:

1. **Returning a reference to a local.** `const std::string& name() { std::string s = ...; return s; }` Compilers warn; treat the warning as an error.
2. **A view of a temporary.** `std::string_view v = make_symbol();` The `std::string` dies at the semicolon. Same for `std::span` over a temporary vector.
3. **Container growth.** `push_back`, `emplace_back`, `insert` and `reserve` may reallocate a `std::vector`. Every pointer, reference and iterator into it is invalid afterwards. `std::deque` keeps references to elements valid on `push_back`/`push_front`, but not iterators. `std::list` and `std::map` never move their elements.
4. **A lambda that captures by reference and runs later.** `[&]` in a callback stored for later captures locals that are gone by the time it runs. Capture by value or move ownership in with an init-capture (C++14): `[buf = std::move(buf)]`.

Replace the index with `Order& best = book.front();` before the `reserve` and `best.qty -= 1` writes into freed memory. Built with `-fsanitize=address,undefined`, the program stops there with `heap-use-after-free`. A single `push_back` reallocates only if the vector happens to be full, and the initial capacity is up to the library, so this bug can hide for a long time.

## Manage resource lifetimes with RAII
id: cpp_raii
minutes: 11
summary: RAII, the rule of zero and the rule of five, move constructors, noexcept moves and moved-from objects.
concepts: RAII, rule of five, move semantics, noexcept, std::exchange, optional

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <optional>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

class Buffer {                                   // owns a raw array: the one class that writes all five
public:
    explicit Buffer(std::size_t n) : data_(new int[n]{}), n_(n) {}
    ~Buffer() { delete[] data_; }

    Buffer(const Buffer& o) : data_(new int[o.n_]), n_(o.n_) {        // copy: a deep copy
        for (std::size_t i = 0; i < n_; ++i) data_[i] = o.data_[i];
    }
    Buffer& operator=(Buffer o) noexcept {       // copy-and-swap: covers copy and move assignment
        std::swap(data_, o.data_);
        std::swap(n_, o.n_);
        return *this;
    }
    Buffer(Buffer&& o) noexcept                  // move: steal, leave the source empty
        : data_(std::exchange(o.data_, nullptr)), n_(std::exchange(o.n_, 0)) {}

    int& operator[](std::size_t i) { return data_[i]; }
    std::size_t size() const { return n_; }

private:
    int* data_;
    std::size_t n_;
};

struct Order {                                   // rule of zero: every member manages itself
    std::string id;
    std::vector<int> fills;
};

int main() {
    Buffer a(3);
    a[0] = 7;
    Buffer b = a;                                // copy constructor
    b[0] = 9;
    assert(a[0] == 7 && b[0] == 9);

    Buffer c = std::move(a);                     // move constructor: no allocation
    assert(c[0] == 7 && a.size() == 0);          // a is valid but empty; only assign to it or destroy it
    a = Buffer(2);                               // reusing a moved-from object by assigning is fine

    static_assert(std::is_nothrow_move_constructible_v<Buffer>);
    static_assert(std::is_nothrow_move_constructible_v<Order>);   // generated, and noexcept

    std::vector<Buffer> v;
    for (int i = 0; i < 100; ++i) v.emplace_back(1000);           // growth moves, never copies

    std::vector<std::optional<Order>> slots(4);  // fixed slots that may be empty
    slots[2].emplace(Order{"o-1", {5, 3}});      // construct in place
    assert(slots[2] && slots[2]->fills.size() == 2 && !slots[0]);
    slots[2].reset();                            // destroy the Order, keep the slot
    std::cout << c.size() << ' ' << v.size() << '\n';
}
```

The program prints `3 100`.

**RAII** ties a resource to an object's lifetime: the constructor acquires it and the destructor releases it. `std::vector` frees its buffer, `std::unique_ptr` deletes, `std::lock_guard` unlocks, `std::ofstream` closes, all in destructors, which also run during exception unwinding.

**Rule of zero.** If every member manages itself (`std::string`, `std::vector`, `std::unique_ptr`, `std::optional`), declare no destructor, copy or move operations, as in `Order`. The compiler-generated ones are correct. **Rule of five:** a class that owns a raw resource, like `Buffer`, writes the destructor, copy constructor, copy assignment, move constructor and move assignment, or deletes the ones that make no sense (`= delete`).

**Move semantics.** `std::move(a)` doesn't move anything; it casts `a` to an rvalue so the move constructor is chosen. The move constructor steals the pointer and leaves the source valid but unspecified (`std::exchange` sets the source and returns the old value in one step). Don't read a moved-from object except to assign to it or destroy it.

**`noexcept` matters.** When a `std::vector` grows, it moves the old elements only if the move constructor is `noexcept` (or the type can't be copied); otherwise it copies them to keep its strong exception guarantee. A missing `noexcept` on a hand-written move constructor silently turns every reallocation into a deep copy. `static_assert(std::is_nothrow_move_constructible_v<T>)` checks it at compile time.

**Slots that may be empty.** `std::vector<T> v(n)` default-constructs n objects. For slots that may hold nothing, use `std::vector<std::optional<T>>`: `emplace` constructs in place, `reset` destroys.

## Write a move-only buffer
id: owned_slab
difficulty: medium
minutes: 20
concepts: RAII, move semantics, rule of five

A market-data decoder keeps price ladders in buffers it gets from an allocator it doesn't control. Write `class Slab`, which owns one buffer of `int`:

- `explicit Slab(std::size_t n)`: get a buffer of `n` zeroed ints with `slab_alloc(n)`. It always allocates, even for `n = 0`.
- `~Slab()`: give the buffer back with `slab_free(p)`, exactly once. A moved-from `Slab` owns nothing.
- Move constructor and move assignment, both `noexcept`. The source is left with size 0 and no buffer. Move-assigning frees the buffer the target held. `a = std::move(a)` leaves `a` unchanged.
- Copying is deleted.
- `std::size_t size() const` and `int& operator[](std::size_t i)`.

The grader defines `slab_alloc` and `slab_free` before your code. It counts live buffers and every free of a pointer it didn't hand out (a double free or a free of garbage). After all slabs are destroyed, both counts must be 0. It also checks at compile time that `Slab` can't be copied and that both moves are `noexcept`.

### Hints
- `std::exchange(other.p_, nullptr)` takes the pointer and empties the source in one step.
- In move assignment, check `this != &other`, free your own buffer, then take the other's.
- `slab_free(nullptr)` is allowed and does nothing, like `delete`.

### Starter
```cpp
#include <cstddef>
#include <utility>

class Slab {
public:
    explicit Slab(std::size_t n) {}
    std::size_t size() const { return 0; }
    int& operator[](std::size_t i) { static int junk; return junk; }
};
```

### Solution
```cpp
#include <cstddef>
#include <utility>

class Slab {
public:
    explicit Slab(std::size_t n) : p_(slab_alloc(n)), n_(n) {}
    ~Slab() { slab_free(p_); }

    Slab(Slab&& other) noexcept
        : p_(std::exchange(other.p_, nullptr)), n_(std::exchange(other.n_, 0)) {}

    Slab& operator=(Slab&& other) noexcept {
        if (this != &other) {
            slab_free(p_);
            p_ = std::exchange(other.p_, nullptr);
            n_ = std::exchange(other.n_, 0);
        }
        return *this;
    }

    Slab(const Slab&) = delete;
    Slab& operator=(const Slab&) = delete;

    std::size_t size() const { return n_; }
    int& operator[](std::size_t i) { return p_[i]; }

private:
    int* p_;
    std::size_t n_;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(ops):
    slots, out = [None, None, None], []
    for op in ops:
        name = op[0]
        if name == "new":
            slots[op[1]] = [0] * op[2]
        elif name == "move":
            i, j = op[1], op[2]
            if i != j:
                slots[i], slots[j] = slots[j], "moved"
        elif name == "set":
            slots[op[1]][op[2]] = op[3]
        elif name == "sum":
            s = slots[op[1]]
            out.append(0 if s == "moved" else sum(s))
        elif name == "size":
            s = slots[op[1]]
            out.append(0 if s == "moved" else len(s))
        elif name == "live":
            out.append(sum(isinstance(s, list) for s in slots))
        elif name == "drop":
            slots[op[1]] = None
    return out + [0, 0]


def rand(seed, n):
    rng = random.Random(seed)
    ops, state = [], [None, None, None]
    for _ in range(n):
        i = rng.randrange(3)
        r = rng.random()
        if r < 0.25 or state[i] is None:
            k = rng.randrange(0, 5)
            ops.append(["new", i, k]); state[i] = k
        elif r < 0.45:
            j = rng.randrange(3)
            if state[j] is None:
                continue
            ops.append(["move", i, j])
            if i != j:
                state[i], state[j] = state[j], 0
        elif r < 0.6 and state[i]:
            ops.append(["set", i, rng.randrange(state[i]), rng.randrange(-9, 10)])
        elif r < 0.7:
            ops.append(["sum", i])
        elif r < 0.8:
            ops.append(["size", i])
        elif r < 0.9:
            ops.append(["live"])
        else:
            ops.append(["drop", i]); state[i] = None
    return ops


def cases():
    fixed = [
        [["new", 0, 3], ["set", 0, 1, 7], ["sum", 0], ["live"]],
        [["new", 0, 2], ["set", 0, 0, 4], ["move", 1, 0], ["size", 0], ["sum", 1], ["live"]],
        [["new", 0, 2], ["new", 1, 3], ["move", 1, 0], ["live"], ["size", 1], ["size", 0]],
        [["new", 0, 2], ["set", 0, 1, 5], ["move", 0, 0], ["sum", 0], ["size", 0], ["live"]],
        [["new", 0, 0], ["live"], ["new", 0, 1], ["live"], ["drop", 0], ["live"]],
        [["new", 0, 1], ["move", 1, 0], ["move", 2, 0], ["live"], ["size", 2], ["move", 1, 2], ["live"]],
        [],
    ]
    return [{"ops": o} for o in fixed] + [{"ops": rand(s, 300), "_name": f"random {s}"} for s in range(5)]


def build():
    return Problem(slug="owned_slab", title="Write a move-only buffer", difficulty="medium",
                   summary="RAII, move semantics, rule of five", params=["ops"], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include <cstddef>
#include <optional>
#include <set>

static std::set<int*> g_live;
static long long g_bad_frees = 0;

int* slab_alloc(std::size_t n) {
    int* p = new int[n]();
    g_live.insert(p);
    return p;
}

void slab_free(int* p) {
    if (p == nullptr) return;
    if (g_live.erase(p) == 0) {
        ++g_bad_frees;  // double free or a pointer we never handed out: don't touch it
        return;
    }
    delete[] p;
}

#include "solution.cpp"

#include <type_traits>

// A shallow copy would free one buffer twice, and a throwing move makes containers copy.
static_assert(!std::is_copy_constructible_v<Slab>, "Slab must not be copy-constructible");
static_assert(!std::is_copy_assignable_v<Slab>, "Slab must not be copy-assignable");
static_assert(std::is_nothrow_move_constructible_v<Slab>, "Slab's move constructor must be noexcept");
static_assert(std::is_nothrow_move_assignable_v<Slab>, "Slab's move assignment must be noexcept");

int main() {
    return gym::serve([](const gym::Json& args) {
        const gym::Json& ops = args[0];
        return gym::timed([&] {
            std::vector<long long> out;
            g_live.clear();
            g_bad_frees = 0;
            {
                std::optional<Slab> slots[3];
                for (const gym::Json& op : ops.items) {
                    auto name = gym::as<std::string>(op.items[0]);
                    std::size_t i = op.items.size() > 1 ? gym::as<std::size_t>(op.items[1]) : 0;
                    if (name == "new") {
                        auto n = gym::as<std::size_t>(op.items[2]);
                        if (slots[i]) *slots[i] = Slab(n); else slots[i].emplace(n);
                    } else if (name == "move") {
                        auto j = gym::as<std::size_t>(op.items[2]);
                        if (slots[i]) *slots[i] = std::move(*slots[j]); else slots[i].emplace(std::move(*slots[j]));
                    } else if (name == "set") {
                        (*slots[i])[gym::as<std::size_t>(op.items[2])] = gym::as<int>(op.items[3]);
                    } else if (name == "sum") {
                        long long s = 0;
                        for (std::size_t k = 0; k < slots[i]->size(); ++k) s += (*slots[i])[k];
                        out.push_back(s);
                    } else if (name == "size") {
                        out.push_back(static_cast<long long>(slots[i]->size()));
                    } else if (name == "live") {
                        out.push_back(static_cast<long long>(g_live.size()));
                    } else if (name == "drop") {
                        slots[i].reset();
                    }
                }
            }
            out.push_back(static_cast<long long>(g_live.size()));
            out.push_back(g_bad_frees);
            return out;
        });
    });
}
```

### Editorial
This is the one class in a program that should write all five special members: it owns a raw resource. Everything that holds a `Slab` (a `std::vector<Slab>`, a struct with a `Slab` member) then follows the rule of zero.

The two `std::exchange` calls are the transfer: the new owner takes the pointer and the old owner forgets it, so exactly one destructor frees it. The grader's counts catch the usual mistakes. Forgetting to null the source frees the buffer twice. Freeing nothing in move assignment leaks the target's old buffer. Skipping the self-move check frees the buffer and then keeps the dangling pointer. Without `noexcept`, a `std::vector<Slab>` still compiles here, because copying is deleted, but in a copyable class it would copy on every growth.

```cpp
#include <cstddef>
#include <utility>

class Slab {
public:
    explicit Slab(std::size_t n) : p_(slab_alloc(n)), n_(n) {}
    ~Slab() { slab_free(p_); }

    Slab(Slab&& other) noexcept
        : p_(std::exchange(other.p_, nullptr)), n_(std::exchange(other.n_, 0)) {}

    Slab& operator=(Slab&& other) noexcept {
        if (this != &other) {
            slab_free(p_);
            p_ = std::exchange(other.p_, nullptr);
            n_ = std::exchange(other.n_, 0);
        }
        return *this;
    }

    Slab(const Slab&) = delete;
    Slab& operator=(const Slab&) = delete;

    std::size_t size() const { return n_; }
    int& operator[](std::size_t i) { return p_[i]; }

private:
    int* p_;
    std::size_t n_;
};
```

## What a move leaves behind
id: cpp_moved_from
minutes: 6
summary: A moved-from object is valid but unspecified. Read what you need before the move, and use std::exchange to take and reset in one step.
concepts: moved-from state, use after move, std::exchange, order of operations

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

struct Upload {
    std::string name;
    std::vector<char> body;
};

int main() {
    std::vector<Upload> sent;
    std::size_t bytes = 0;

    Upload up{"trace.json", std::vector<char>(1000)};
    bytes += up.body.size();                         // read first...
    sent.push_back(std::move(up));                   // ...then give it away
    up = Upload{"next.json", {}};                    // assigning makes it usable again
    assert(up.name == "next.json");

    std::vector<int> pending{1, 2, 3};
    std::vector<int> batch = std::exchange(pending, {});   // take the contents, leave a known empty vector
    pending.push_back(4);
    assert(batch.size() == 3 && pending.size() == 1);

    int n = 7;
    int m = std::move(n);                            // no move constructor: a plain copy
    assert(n == 7 && m == 7);
    std::cout << bytes << ' ' << sent.back().body.size() << '\n';
}
```

The program prints `1000 1000`.

`std::move(x)` says "I no longer need the value of `x`". After the move, `x` still exists and will still be destroyed, and for standard library types it is **valid but unspecified**: you may destroy it, assign to it, or call functions with no precondition such as `clear()`. You may ask for its `size()`, but the answer means nothing. In practice a moved-from `std::vector` is empty and a moved-from short `std::string` may or may not be, so code that reads one often passes its tests.

A few types promise more. A moved-from `std::unique_ptr` is null, and so is a `std::shared_ptr`.

Neither the compiler nor AddressSanitizer reports a use after move, since nothing invalid happens to the memory. `clang-tidy` does (`bugprone-use-after-move`). The habits that prevent it: make the move the **last** use of the variable, and when a member has to be emptied and reused, take its contents with `std::exchange(member, {})`, which says what is left behind.

## Fix the bug: count what was sent
id: fix_batcher
difficulty: easy
minutes: 10
concepts: debugging, use after move, std::exchange, counters

A log shipper collects rows and sends them in batches. `add(row)` appends a row and sends the batch once it holds `limit` rows. `flush()` sends whatever is pending, if anything. After that, `rows_sent()` is the number of rows sent and `longest_sent()` the length of the longest row sent, both over all batches. `batches()` returns the batches in order.

The batches arrive complete, but the dashboard shows 0 rows sent. No sanitizer complains. Fix the class.

### Hints
- In `flush`, what does `pending_` hold at the moment the counters are updated?
- Update the counters before the move, or take the batch out first with `std::exchange(pending_, {})` and count that.

### Starter
```cpp
#include <algorithm>
#include <cstddef>
#include <string>
#include <utility>
#include <vector>

class Batcher {
public:
    explicit Batcher(std::size_t limit) : limit_(limit) {}

    void add(std::string row) {
        pending_.push_back(std::move(row));
        if (pending_.size() == limit_) flush();
    }

    void flush() {
        if (pending_.empty()) return;
        batches_.push_back(std::move(pending_));
        rows_sent_ += pending_.size();
        for (const std::string& row : pending_) longest_sent_ = std::max(longest_sent_, row.size());
    }

    const std::vector<std::vector<std::string>>& batches() const { return batches_; }
    std::size_t rows_sent() const { return rows_sent_; }
    std::size_t longest_sent() const { return longest_sent_; }

private:
    std::size_t limit_;
    std::vector<std::string> pending_;
    std::vector<std::vector<std::string>> batches_;
    std::size_t rows_sent_ = 0, longest_sent_ = 0;
};
```

### Solution
```cpp
#include <algorithm>
#include <cstddef>
#include <string>
#include <utility>
#include <vector>

class Batcher {
public:
    explicit Batcher(std::size_t limit) : limit_(limit) {}

    void add(std::string row) {
        pending_.push_back(std::move(row));
        if (pending_.size() == limit_) flush();
    }

    void flush() {
        if (pending_.empty()) return;
        rows_sent_ += pending_.size();                          // read before the move
        for (const std::string& row : pending_) longest_sent_ = std::max(longest_sent_, row.size());
        batches_.push_back(std::exchange(pending_, {}));        // and leave a known empty vector
    }

    const std::vector<std::vector<std::string>>& batches() const { return batches_; }
    std::size_t rows_sent() const { return rows_sent_; }
    std::size_t longest_sent() const { return longest_sent_; }

private:
    std::size_t limit_;
    std::vector<std::string> pending_;
    std::vector<std::vector<std::string>> batches_;
    std::size_t rows_sent_ = 0, longest_sent_ = 0;
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(limit, rows):
    """A row of None is a call to flush()."""
    batches, pending = [], []

    def flush():
        if pending:
            batches.append(list(pending))
            pending.clear()

    for row in rows:
        if row is None:
            flush()
            continue
        pending.append(row)
        if len(pending) == limit:
            flush()
    flush()
    sent = [row for batch in batches for row in batch]
    return {"batches": batches, "rows_sent": len(sent), "longest_sent": max(map(len, sent), default=0)}


CASES = [
    [2, ["start", "disk full", "retry"]],
    [3, []],
    [1, ["a", "bb", ""]],
    [10, ["one", None, None, "a row longer than the small-string buffer", None, "three"]],
    [4, [f"row {i}" * (i % 5) for i in range(50)]],
]


def cases():
    return [{"limit": l, "rows": r} for l, r in CASES]


def build():
    return Problem(slug="fix_batcher", title="Fix the bug: count what was sent", difficulty="easy",
                   summary="debugging, use after move, std::exchange, counters", params=["limit", "rows"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <optional>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto limit = gym::as<std::size_t>(args[0]);
        auto rows = gym::as<std::vector<std::optional<std::string>>>(args[1]);
        return gym::timed([&] {
            Batcher batcher(limit);
            for (const auto& row : rows) {
                if (row) batcher.add(*row);
                else batcher.flush();
            }
            batcher.flush();
            return gym::Raw{"{\"batches\":" + gym::dump(batcher.batches()) + ",\"rows_sent\":" + gym::dump(batcher.rows_sent()) +
                            ",\"longest_sent\":" + gym::dump(batcher.longest_sent()) + "}"};
        });
    });
}
```

### Editorial
`flush` gives `pending_` away and then asks it how many rows it had. A moved-from `std::vector` is empty in every common implementation, so the counters add 0. No memory is misused, which is why the sanitizers stay silent: this kind of bug is found by tests that check the numbers, or by `clang-tidy`.

Moving the two counter lines above the `push_back` is the whole fix. `std::exchange(pending_, {})` adds a guarantee the original lacked: the class goes on using `pending_`, and the standard says only that a moved-from vector is valid, not that it is empty. Marking the last use of a value with `std::move`, and never reading it below that line, makes the order visible to the next reader.

## Containers of move-only values
id: cpp_move_only
minutes: 6
summary: Store, move out and destroy objects that can't be copied, and return "maybe a value" with optional.
concepts: move-only types, emplace_back, std::move, optional, object lifetime

```cpp
#include <cassert>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

struct Job {
    static inline int live = 0;                     // how many Jobs exist right now
    std::unique_ptr<std::string> name;              // makes Job move-only
    explicit Job(std::string n) : name(std::make_unique<std::string>(std::move(n))) { ++live; }
    Job(Job&& o) noexcept : name(std::move(o.name)) { ++live; }
    Job& operator=(Job&&) noexcept = default;
    ~Job() { --live; }
};

std::optional<Job> take_last(std::vector<Job>& jobs) {
    if (jobs.empty()) return std::nullopt;
    Job out = std::move(jobs.back());               // move the value out...
    jobs.pop_back();                                // ...then destroy the moved-from shell
    return out;
}

int main() {
    {
        std::vector<Job> jobs;
        jobs.reserve(4);
        jobs.emplace_back("build");                 // constructed in place, no temporary
        jobs.push_back(Job("test"));                // a temporary, then moved in
        // jobs.push_back(jobs[0]);                 // error: Job can't be copied
        assert(Job::live == 2);

        auto last = take_last(jobs);
        assert(last && *last->name == "test" && jobs.size() == 1 && Job::live == 2);
        last.reset();                               // destroys the Job inside
        assert(Job::live == 1);
        auto first = take_last(jobs);
        assert(first && *first->name == "build" && jobs.empty() && !take_last(jobs));
    }
    std::cout << Job::live << '\n';
}
```

The program prints `0`.

A type with a deleted or missing copy constructor, such as one holding a `std::unique_ptr`, is **move-only**. `std::vector` handles it: `emplace_back(args...)` constructs the element in place, `push_back(std::move(x))` moves it in, and reallocation moves elements because the move constructor is `noexcept`. Anything that would copy, like `push_back(v[0])` or `std::vector<Job> b = a;`, fails to compile.

To take an element out, move it into a local, then `pop_back()` to destroy the moved-from shell. Reading `back()` after `pop_back()` is undefined behavior. `std::optional<T>` returns "a `T` or nothing" without a heap allocation: `return std::nullopt;` for nothing, `return out;` moves the local in. `reset()` destroys the contained object.

Counting live objects in the constructors and destructor, as `Job::live` does, is a cheap way to test that a container neither leaks nor destroys twice: after every operation the count must match what the container holds.

## Hold move-only orders in a stack
id: bounded_stack
difficulty: medium
minutes: 20
concepts: templates, move semantics, optional

An order router parks orders it can't send yet, newest first, up to a fixed limit. Implement `template <class T> class Stack`:

- `explicit Stack(std::size_t capacity)`.
- `bool push(T value)`: if the stack is full, return `false` and let `value` be destroyed. Otherwise store it and return `true`.
- `std::optional<T> pop()`: remove and return the newest element, or `std::nullopt` if empty.
- `const T& top() const`: the newest element (only called when not empty).
- `std::size_t size() const`.

The grader stores the same `Order` type as the ring buffer lab: move-only, no default constructor, and it counts live objects. After every operation the live count must equal `size()`, and after the stack is destroyed it must be 0.

`push(1), push(2), pop() → 2, top() → 1`.

### Hints
- A `std::vector<T>` grows only when you add an element, so it never needs a default `T`. Call `reserve(capacity)` once.
- `push_back(std::move(value))` moves the order in. `std::move(items_.back())` moves it out, then `pop_back()` destroys the moved-from shell.
- `std::vector<T> items_(capacity)` would try to default-construct `capacity` orders and doesn't compile.

### Starter
```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Stack {
public:
    explicit Stack(std::size_t capacity) {}
    bool push(T value) { return false; }
    std::optional<T> pop() { return std::nullopt; }
    const T& top() const { return *static_cast<const T*>(nullptr); }
    std::size_t size() const { return 0; }
};
```

### Solution
```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Stack {
public:
    explicit Stack(std::size_t capacity) : capacity_(capacity) { items_.reserve(capacity); }

    bool push(T value) {
        if (items_.size() == capacity_) return false;
        items_.push_back(std::move(value));
        return true;
    }

    std::optional<T> pop() {
        if (items_.empty()) return std::nullopt;
        std::optional<T> out(std::move(items_.back()));
        items_.pop_back();
        return out;
    }

    const T& top() const { return items_.back(); }
    std::size_t size() const { return items_.size(); }

private:
    std::vector<T> items_;
    std::size_t capacity_;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(capacity, ops):
    st, out = [], []
    for op in ops:
        if op[0] == "push":
            ok = len(st) < capacity
            if ok:
                st.append(op[1])
            out.append(int(ok))
        elif op[0] == "pop":
            out.append(st.pop() if st else -1)
        elif op[0] == "top":
            out.append(st[-1])
        else:
            out.append(len(st))
    return out + [0]


def rand(seed, n, capacity):
    rng = random.Random(seed)
    ops, size, k = [], 0, 1
    for _ in range(n):
        r = rng.random()
        if r < 0.5:
            ops.append(["push", k]); k += 1; size = min(size + 1, capacity)
        elif r < 0.7:
            ops.append(["pop"]); size = max(0, size - 1)
        elif r < 0.85 and size:
            ops.append(["top"])
        else:
            ops.append(["alive"])
    return {"capacity": capacity, "ops": ops}


def cases():
    p = lambda i: ["push", i]
    fixed = [
        (3, [p(1), p(2), ["pop"], ["top"], ["alive"]]),
        (2, [p(1), p(2), p(3), ["alive"], ["pop"], ["pop"], ["pop"], ["alive"]]),
        (1, [["pop"], p(5), p(6), ["top"], ["alive"]]),
        (0, [p(1), ["alive"], ["pop"]]),
        (4, [p(1), p(2), p(3), ["alive"]]),
    ]
    return [{"capacity": c, "ops": o} for c, o in fixed] + [
        {**rand(s, 300, c), "_name": f"random cap {c}"} for s, c in [(1, 1), (2, 4), (3, 16)]]


def build():
    return Problem(slug="bounded_stack", title="Hold move-only orders in a stack", difficulty="medium",
                   summary="templates, move semantics, optional", params=["capacity", "ops"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

struct Order {
    static inline long long alive = 0;
    long long id;
    explicit Order(long long i) : id(i) { ++alive; }
    Order(Order&& other) noexcept : id(other.id) { other.id = -1; ++alive; }
    Order& operator=(Order&& other) noexcept { id = other.id; other.id = -1; return *this; }
    Order(const Order&) = delete;
    Order& operator=(const Order&) = delete;
    ~Order() { --alive; }
};

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<std::size_t>(args[0]);
        const gym::Json& ops = args[1];
        return gym::timed([&] {
            std::vector<long long> out;
            Order::alive = 0;
            {
                Stack<Order> st(capacity);
                for (const gym::Json& op : ops.items) {
                    auto name = gym::as<std::string>(op.items[0]);
                    if (name == "push") {
                        out.push_back(st.push(Order(gym::as<long long>(op.items[1]))));
                    } else if (name == "pop") {
                        std::optional<Order> got = st.pop();
                        out.push_back(got ? got->id : -1);
                    } else if (name == "top") {
                        const Stack<Order>& view = st;
                        out.push_back(view.top().id);
                    } else {
                        out.push_back(Order::alive);
                    }
                }
            }
            out.push_back(Order::alive);
            return out;
        });
    });
}
```

### Editorial
`std::vector<T>` already knows how to hold move-only types without default construction: storage is reserved raw and each element is constructed by `push_back`. So this class needs no special members (rule of zero), and moving a `Stack` moves the vector.

`pop` has to move the element out *before* `pop_back` destroys it, and return it by value: returning `const T&` to `back()` would dangle as soon as the element is popped. The next lab keeps the same element rules but adds wrap-around, so a vector alone is no longer enough.

```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Stack {
public:
    explicit Stack(std::size_t capacity) : capacity_(capacity) { items_.reserve(capacity); }

    bool push(T value) {
        if (items_.size() == capacity_) return false;
        items_.push_back(std::move(value));
        return true;
    }

    std::optional<T> pop() {
        if (items_.empty()) return std::nullopt;
        std::optional<T> out(std::move(items_.back()));
        items_.pop_back();
        return out;
    }

    const T& top() const { return items_.back(); }
    std::size_t size() const { return items_.size(); }

private:
    std::vector<T> items_;
    std::size_t capacity_;
};
```

## Trace the ring
id: ring_trace
minutes: 5
summary: Slots, head and size through an eviction and a pop, and the leak a missing reset causes.
concepts: ring buffers, optional, object lifetime

A ring of capacity 3 stores `std::optional<Order>` slots. `head` is the slot of the oldest order, `size` how many are stored. Element `i` lives in slot `(head + i) % 3`. `·` is an empty slot.

| Operation | Slots | head | size | live `Order`s | returns |
|---|---|---|---|---|---|
| start | `· · ·` | 0 | 0 | 0 | |
| push 1 | `1 · ·` | 0 | 1 | 1 | false |
| push 2 | `1 2 ·` | 0 | 2 | 2 | false |
| push 3 | `1 2 3` | 0 | 3 | 3 | false |
| push 4 | `4 2 3` | 1 | 3 | 3 | true: 1 evicted |
| pop | `4 · 3` | 2 | 2 | 2 | 2 |
| `[1]` | | | | | slot (2 + 1) % 3 = 0, order 4 |

On the eviction row the ring first `reset`s slot 0, destroying order 1, then constructs order 4 there.

**The failure case.** If `pop` moves the order out of slot 1 but doesn't `reset` the slot, the slot still holds a moved-from `Order`: slots `4 ⟨moved⟩ 3`, size 2, but 3 live objects. For an `Order` that owns a socket or a buffer, that moved-from shell may still hold a resource until the slot happens to be reused. The grader's live count catches it.

## Build a ring buffer for move-only orders
id: ring_buffer
difficulty: hard
minutes: 40
concepts: RAII, move semantics, templates, optional

A gateway keeps the last `capacity` outbound orders for replay. Implement `template <class T> class Ring`:

- `explicit Ring(std::size_t capacity)`: capacity ≥ 1.
- `bool push(T value)`: append. If the ring is full, destroy the oldest element first and return `true`. Otherwise return `false`.
- `std::optional<T> pop()`: remove and return the oldest element, or `std::nullopt` if empty.
- `T& operator[](std::size_t i)` and the `const` overload: element `i`, counting from the oldest (`i < size()`).
- `std::size_t size() const`.
- The ring must be movable: `Ring<T> b = std::move(a);` leaves `b` with `a`'s contents.

The grader uses an `Order` type that is **move-only and has no default constructor**, and counts live `Order` objects. At every check the number of live `Order`s must equal `size()`: an evicted or popped slot must not keep a moved-from object around. After the ring is destroyed, zero must remain.

### Hints
- `std::vector<std::optional<T>>` gives you slots that can be empty, and `emplace`/`reset` construct and destroy.
- Track `head_` (index of the oldest) and `size_`. Element `i` lives at `(head_ + i) % capacity`.
- After moving the value out of a slot, `reset()` it so the moved-from shell is destroyed now, not when the slot is reused.
- With only standard members, the generated move constructor is correct (rule of zero).

### Starter
```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Ring {
public:
    explicit Ring(std::size_t capacity) {}

    bool push(T value) { return false; }
    std::optional<T> pop() { return std::nullopt; }
    T& operator[](std::size_t i) { return *static_cast<T*>(nullptr); }
    const T& operator[](std::size_t i) const { return *static_cast<const T*>(nullptr); }
    std::size_t size() const { return 0; }
};
```

### Solution
```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Ring {
public:
    explicit Ring(std::size_t capacity) : slots_(capacity) {}

    bool push(T value) {
        bool evicted = size_ == slots_.size();
        if (evicted) {
            slots_[head_].reset();
            head_ = (head_ + 1) % slots_.size();
            --size_;
        }
        slots_[(head_ + size_) % slots_.size()].emplace(std::move(value));
        ++size_;
        return evicted;
    }

    std::optional<T> pop() {
        if (size_ == 0) return std::nullopt;
        std::optional<T> out(std::move(*slots_[head_]));
        slots_[head_].reset();
        head_ = (head_ + 1) % slots_.size();
        --size_;
        return out;
    }

    T& operator[](std::size_t i) { return *slots_[(head_ + i) % slots_.size()]; }
    const T& operator[](std::size_t i) const { return *slots_[(head_ + i) % slots_.size()]; }
    std::size_t size() const { return size_; }

private:
    std::vector<std::optional<T>> slots_;
    std::size_t head_ = 0;
    std::size_t size_ = 0;
};
```

### Files
```python file=problem.py
import random
from collections import deque

from gymkit.spec import Problem


def reference(capacity, ops):
    ring, out = deque(), []
    for op in ops:
        if op[0] == "push":
            evicted = len(ring) == capacity
            if evicted:
                ring.popleft()
            ring.append(op[1])
            out.append(int(evicted))
        elif op[0] == "pop":
            out.append(ring.popleft() if ring else -1)
        elif op[0] == "at":
            out.append(ring[op[1]])
        elif op[0] in ("size", "alive"):
            out.append(len(ring))
        elif op[0] != "move":
            raise ValueError(op[0])
    return out + [0]


def rand(seed, n, capacity):
    rng = random.Random(seed)
    ops, size, next_id = [], 0, 1
    for _ in range(n):
        r = rng.random()
        if r < 0.5:
            ops.append(["push", next_id]); next_id += 1; size = min(size + 1, capacity)
        elif r < 0.65:
            ops.append(["pop"]); size = max(size - 1, 0)
        elif r < 0.8 and size:
            ops.append(["at", rng.randrange(size)])
        elif r < 0.9:
            ops.append(["alive"])
        elif r < 0.95:
            ops.append(["move"])
        else:
            ops.append(["size"])
    return {"capacity": capacity, "ops": ops}


def cases():
    p = lambda i: ["push", i]
    fixed = [
        (3, [p(1), p(2), ["size"], ["at", 0], ["at", 1], ["alive"]]),
        (2, [p(1), p(2), p(3), ["at", 0], ["at", 1], ["alive"], ["pop"], ["alive"], ["pop"], ["pop"], ["alive"]]),
        (1, [p(1), p(2), p(3), ["alive"], ["pop"], ["pop"], ["alive"]]),
        (4, [["pop"], ["size"], ["alive"]]),
        (3, [p(1), p(2), ["pop"], p(3), p(4), p(5), ["at", 0], ["at", 2], ["alive"]]),
        (2, [p(7), ["move"], ["at", 0], p(8), ["move"], p(9), ["at", 0], ["at", 1], ["alive"]]),
        (5, []),
    ]
    return [{"capacity": c, "ops": o} for c, o in fixed] + [
        {**rand(s, 400, c), "_name": f"random cap {c}"} for s, c in [(1, 1), (2, 3), (3, 7), (4, 64)]]


def build():
    return Problem(slug="ring_buffer", title="Build a ring buffer for move-only orders", difficulty="hard",
                   summary="RAII, move semantics, templates, optional", params=["capacity", "ops"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

struct Order {
    static inline long long alive = 0;
    long long id;
    explicit Order(long long i) : id(i) { ++alive; }
    Order(Order&& other) noexcept : id(other.id) { other.id = -1; ++alive; }
    Order& operator=(Order&& other) noexcept { id = other.id; other.id = -1; return *this; }
    Order(const Order&) = delete;
    Order& operator=(const Order&) = delete;
    ~Order() { --alive; }
};

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<std::size_t>(args[0]);
        const gym::Json& ops = args[1];
        return gym::timed([&] {
            std::vector<long long> out;
            Order::alive = 0;
            {
                auto ring = std::make_unique<Ring<Order>>(capacity);
                for (const gym::Json& op : ops.items) {
                    auto name = gym::as<std::string>(op.items[0]);
                    if (name == "push") {
                        out.push_back(ring->push(Order(gym::as<long long>(op.items[1]))));
                    } else if (name == "pop") {
                        std::optional<Order> got = ring->pop();
                        out.push_back(got ? got->id : -1);
                    } else if (name == "at") {
                        const Ring<Order>& view = *ring;
                        auto i = gym::as<std::size_t>(op.items[1]);
                        out.push_back(view[i].id == (*ring)[i].id ? view[i].id : -2);   // -2: the two overloads disagree
                    } else if (name == "size") {
                        out.push_back(static_cast<long long>(ring->size()));
                    } else if (name == "alive") {
                        out.push_back(Order::alive);
                    } else if (name == "move") {
                        auto moved = std::make_unique<Ring<Order>>(std::move(*ring));
                        ring = std::move(moved);
                    }
                }
            }
            out.push_back(Order::alive);
            return out;
        });
    });
}
```

### Editorial
`std::optional<T>` is the slot: it reserves aligned storage for a `T`, constructs one on `emplace`, destroys it on `reset` and in its own destructor. That gives correct behavior for types without a default constructor and with move-only semantics, and the class needs no destructor or move operations of its own: `std::vector`'s are right (rule of zero).

The live-object check catches the common shortcuts:

- `std::vector<T> slots_(capacity)` doesn't compile for a type with no default constructor.
- Moving out of a slot without `reset()` leaves a moved-from `Order` alive until the slot is overwritten. For a type that owns a socket or a lock, "moved-from" may still hold something, and the count makes the leak visible.
- Raw `new T[capacity]` default-constructs too. Raw byte storage works, but then you need a destructor that destroys exactly the live range, plus correct move and deleted copy operations. A missing one shows up as a non-zero final count or a double destruction.

Every operation is O(1). The `const` `operator[]` is exercised separately: forgetting it means a `const Ring&` can't be read.

```cpp
#include <cstddef>
#include <optional>
#include <utility>
#include <vector>

template <class T>
class Ring {
public:
    explicit Ring(std::size_t capacity) : slots_(capacity) {}

    bool push(T value) {
        bool evicted = size_ == slots_.size();
        if (evicted) {
            slots_[head_].reset();
            head_ = (head_ + 1) % slots_.size();
            --size_;
        }
        slots_[(head_ + size_) % slots_.size()].emplace(std::move(value));
        ++size_;
        return evicted;
    }

    std::optional<T> pop() {
        if (size_ == 0) return std::nullopt;
        std::optional<T> out(std::move(*slots_[head_]));
        slots_[head_].reset();
        head_ = (head_ + 1) % slots_.size();
        --size_;
        return out;
    }

    T& operator[](std::size_t i) { return *slots_[(head_ + i) % slots_.size()]; }
    const T& operator[](std::size_t i) const { return *slots_[(head_ + i) % slots_.size()]; }
    std::size_t size() const { return size_; }

private:
    std::vector<std::optional<T>> slots_;
    std::size_t head_ = 0;
    std::size_t size_ = 0;
};
```

## Raw storage and placement new
id: cpp_placement_new
minutes: 9
summary: Reserve aligned memory without creating objects, construct and destroy them by hand, and move them to a bigger block.
concepts: placement new, std::byte, alignas, std::destroy_at, uninitialized memory

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <memory>
#include <new>
#include <string>
#include <utility>

int main() {
    // Room for 3 strings inside this scope. No string exists yet.
    alignas(std::string) std::byte room[3 * sizeof(std::string)];
    std::string* slots = reinterpret_cast<std::string*>(room);

    std::construct_at(slots + 0, "alpha");           // C++20's name for: new (slots + 0) std::string("alpha")
    std::construct_at(slots + 1, 20, 'x');
    assert(slots[1].size() == 20);

    // A bigger block from the heap, also without objects in it.
    std::allocator<std::string> alloc;
    std::string* bigger = alloc.allocate(6);
    std::uninitialized_move(slots, slots + 2, bigger);   // move-construct into raw memory
    std::destroy(slots, slots + 2);                  // the moved-from strings still need destroying
    std::construct_at(bigger + 2, "gamma");

    std::string all;
    for (int i = 0; i < 3; ++i) all += bigger[i][0];
    std::destroy(bigger, bigger + 3);                // destroy exactly what was constructed...
    alloc.deallocate(bigger, 6);                     // ...then free the memory
    std::cout << all << '\n';
}
```

The program prints `axg`.

`new T[n]` does two things: it gets memory and default-constructs `n` objects. Containers need them apart, because capacity is memory without objects. That's how `std::vector` can hold a type with no default constructor, and why `reserve(1000)` constructs nothing.

- **Get raw memory.** Inside an object: an array of `std::byte` with `alignas(T)`. On the heap: `std::allocator<T>::allocate(n)`, which handles alignment. Memory from a plain `new std::byte[n]` isn't aligned enough for a type declared `alignas(64)`.
- **Create an object in it.** `std::construct_at(p, args...)`, or placement new, `new (p) T(args...)`. Assigning (`*p = value`) is wrong here: assignment expects an object to exist already.
- **Destroy it.** `std::destroy_at(p)` or `std::destroy(first, last)`. The memory is never destroyed for you: whoever constructed the objects destroys exactly those, once, including moved-from ones.

A container that keeps a few elements **inside itself** and goes to the heap only when it outgrows them saves an allocation in the common case. `std::string` does this for short strings; LLVM's `SmallVector` and Abseil's `InlinedVector` do it for any type. The price is that moving such a container has two cases: a heap block is handed over, but inline elements must be moved one by one, since they live inside the source.

## Write a vector with inline storage
id: small_vector
difficulty: hard
minutes: 40
concepts: placement new, aligned storage, rule of five, growth, move semantics

Most requests carry only a few headers, so a server keeps them in a vector whose first `N` elements need no allocation. Implement `template <class T, std::size_t N> class SmallVector` (`N ≥ 1`):

- A default constructor, `void push_back(T value)`, `T& operator[](std::size_t i)`, `std::size_t size() const`, `std::size_t capacity() const`.
- Up to `N` elements live inside the object: capacity is `N` and nothing is allocated. When a full vector gets another element, the capacity doubles and all elements move to the heap. Growth **moves** elements, never copies them.
- A copy constructor and copy assignment that make deep copies.
- A move constructor and move assignment, both `noexcept`. The source is left empty (size 0) and can be used again. A heap block is handed over without touching its elements; inline elements are moved one by one.
- A destructor. Every element is destroyed exactly once, and assigning a vector to itself changes nothing.

`T` may be move-only (then the copies are never used), may have no default constructor and may need more than 16-byte alignment. Its move constructor doesn't throw.

The grader counts live objects, copies and moves, and checks that small vectors keep their elements inside themselves.

### Hints
- Members: `alignas(T) std::byte inline_[N * sizeof(T)];`, `T* data_`, `std::size_t size_`, `std::size_t capacity_`. `data_` points at `inline_` or at the heap block.
- Growing: allocate the new block, `std::uninitialized_move` into it, `std::destroy` the old elements, free the old block if it was on the heap.
- Write two helpers, `void clear_and_free()` (destroy, free, go back to inline) and `void take(SmallVector& other)` (assumes `*this` is empty). The move constructor, move assignment and destructor are then one or two lines each.
- `data_ = std::allocator<T>{}.allocate(n)` and `deallocate(data_, capacity_)` handle over-aligned types.

### Starter
```cpp
#include <cstddef>

template <class T, std::size_t N>
class SmallVector {
public:
    SmallVector() = default;
    SmallVector(const SmallVector& other) {}
    SmallVector(SmallVector&& other) noexcept {}
    SmallVector& operator=(const SmallVector& other) { return *this; }
    SmallVector& operator=(SmallVector&& other) noexcept { return *this; }
    ~SmallVector() {}

    void push_back(T value) {}
    T& operator[](std::size_t i) { return *static_cast<T*>(nullptr); }
    std::size_t size() const { return 0; }
    std::size_t capacity() const { return N; }
};
```

### Solution
```cpp
#include <cstddef>
#include <memory>
#include <utility>

template <class T, std::size_t N>
class SmallVector {
public:
    SmallVector() = default;
    SmallVector(const SmallVector& other) {
        if (other.size_ > N) {
            data_ = std::allocator<T>{}.allocate(other.capacity_);
            capacity_ = other.capacity_;
        }
        for (; size_ < other.size_; ++size_) std::construct_at(data_ + size_, std::as_const(other.data_[size_]));
    }
    SmallVector(SmallVector&& other) noexcept { take(other); }
    SmallVector& operator=(const SmallVector& other) {
        if (this != &other) {
            SmallVector copy(other);                 // if copying throws, *this is unchanged
            clear_and_free();
            take(copy);
        }
        return *this;
    }
    SmallVector& operator=(SmallVector&& other) noexcept {
        if (this != &other) {
            clear_and_free();
            take(other);
        }
        return *this;
    }
    ~SmallVector() { clear_and_free(); }

    void push_back(T value) {
        if (size_ == capacity_) grow();
        std::construct_at(data_ + size_, std::move(value));
        ++size_;
    }
    T& operator[](std::size_t i) { return data_[i]; }
    std::size_t size() const { return size_; }
    std::size_t capacity() const { return capacity_; }

private:
    T* inline_data() { return reinterpret_cast<T*>(inline_); }
    bool on_heap() { return data_ != inline_data(); }

    void grow() {
        T* bigger = std::allocator<T>{}.allocate(2 * capacity_);
        std::uninitialized_move(data_, data_ + size_, bigger);
        std::destroy(data_, data_ + size_);
        if (on_heap()) std::allocator<T>{}.deallocate(data_, capacity_);
        data_ = bigger;
        capacity_ *= 2;
    }

    void clear_and_free() {
        std::destroy(data_, data_ + size_);
        if (on_heap()) std::allocator<T>{}.deallocate(data_, capacity_);
        data_ = inline_data();
        size_ = 0;
        capacity_ = N;
    }

    void take(SmallVector& other) {                  // *this is empty and inline
        if (other.on_heap()) {
            data_ = std::exchange(other.data_, other.inline_data());
            capacity_ = std::exchange(other.capacity_, N);
        } else {
            std::uninitialized_move(other.data_, other.data_ + other.size_, data_);
            std::destroy(other.data_, other.data_ + other.size_);
        }
        size_ = std::exchange(other.size_, 0);
    }

    alignas(T) std::byte inline_[N * sizeof(T)];
    T* data_ = inline_data();
    std::size_t size_ = 0;
    std::size_t capacity_ = N;
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem

EXPECTED = {
    "inline": [[1, 2, 3], 4, True],
    "grow": [list(range(20)), 32, False, 0],
    "copy": [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 60], [1, 20], [1, 2]],
    "move heap": [list(range(9)), 0, 0, True, [7]],
    "move inline": [[0, 1, 2], 0, 0, True, [7]],
    "assign": [[5, 6], [0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5]],
    "self": [[1, 2, 3], [0, 1, 2, 3, 4, 5]],
    "own element": [[1, 2, 3, 4, 1]],
    "move only": [15, 15],
    "aligned": [True, True],
}


def reference(kind, n):
    """Every kind also reports the objects still alive afterwards: 0."""
    return [n * (n - 1) // 2, 0] if kind == "many" else [EXPECTED[kind], 0]


def cases():
    return [{"kind": k, "n": 0} for k in EXPECTED] + [{"kind": "many", "n": 200_000, "_name": "200 000 elements"}]


def big(seed=0):
    return {"kind": "many", "n": 2_000_000 + seed % 7}


def build():
    return Problem(slug="small_vector", title="Write a vector with inline storage", difficulty="hard",
                   summary="placement new, aligned storage, rule of five, growth, move semantics", params=["kind", "n"],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <cstdint>
#include <memory>
#include <string>
#include <type_traits>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

long long alive = 0, copies = 0, moves = 0;

struct Item {                                        // no default constructor, counts everything
    int id;
    explicit Item(int i) : id(i) { ++alive; }
    Item(const Item& o) : id(o.id) { ++alive; ++copies; }
    Item(Item&& o) noexcept : id(o.id) { o.id = -1; ++alive; ++moves; }
    Item& operator=(const Item& o) { id = o.id; ++copies; return *this; }
    Item& operator=(Item&& o) noexcept { id = o.id; o.id = -1; ++moves; return *this; }
    ~Item() { --alive; }
};
struct alignas(64) Wide {
    int x;
    explicit Wide(int i) : x(i) {}
};
using Items = SmallVector<Item, 4>;
static_assert(std::is_nothrow_move_constructible_v<Items> && std::is_nothrow_move_assignable_v<Items>,
              "SmallVector's moves must be noexcept");

Items filled(int n) {
    Items v;
    for (int i = 0; i < n; ++i) v.push_back(Item(i));
    return v;
}
template <class V>
bool inside(V& v) {
    auto p = reinterpret_cast<std::uintptr_t>(&v[0]), self = reinterpret_cast<std::uintptr_t>(&v);
    return p >= self && p < self + sizeof(v);
}
std::string ids(Items& v) {
    std::vector<int> out;
    for (std::size_t i = 0; i < v.size(); ++i) out.push_back(v[i].id);
    return gym::dump(out);
}

std::string check(const std::string& kind) {
    std::string out = "[";
    auto put = [&](const std::string& s) { out += (out.size() > 1 ? "," : "") + s; };
    if (kind == "inline") {
        Items v;
        for (int i = 1; i <= 3; ++i) v.push_back(Item(i));
        put(ids(v)); put(gym::dump(v.capacity())); put(gym::dump(v.size() && inside(v)));
    } else if (kind == "grow") {
        Items v = filled(20);
        put(ids(v)); put(gym::dump(v.capacity())); put(gym::dump(v.size() && inside(v))); put(gym::dump(copies));
    } else if (kind == "copy") {
        Items a, s;
        for (int i = 1; i <= 6; ++i) a.push_back(Item(i));
        Items b = a;
        if (b.size() == 6) b[5].id = 60;
        s.push_back(Item(1)); s.push_back(Item(2));
        Items t = s;
        if (s.size() == 2) s[1].id = 20;
        put(ids(a)); put(ids(b)); put(ids(s)); put(ids(t));
    } else if (kind == "move heap" || kind == "move inline") {
        Items a = filled(kind == "move heap" ? 9 : 3);
        long long before = moves;
        const void* block = a.size() ? &a[0] : nullptr;
        Items b = std::move(a);
        bool ok = kind == "move heap" ? moves == before && b.size() && block == &b[0]
                                      : moves == before + 3 && b.size() && inside(b);
        put(ids(b)); put(gym::dump(a.size())); put(gym::dump(copies)); put(gym::dump(ok));
        a.push_back(Item(7));                        // the source is usable again
        put(ids(a));
    } else if (kind == "assign") {
        Items a = filled(9), b = filled(2), big = filled(6);
        Items two;
        two.push_back(Item(5)); two.push_back(Item(6));
        a = std::move(two);                          // heap <- inline
        b = big;                                     // inline <- heap copy
        put(ids(a)); put(ids(b)); put(ids(big));
    } else if (kind == "self") {
        Items a, b = filled(6);
        for (int i = 1; i <= 3; ++i) a.push_back(Item(i));
        Items &ra = a, &rb = b;
        a = ra; b = rb;
        a = std::move(ra); b = std::move(rb);
        put(ids(a)); put(ids(b));
    } else if (kind == "own element") {
        Items v;
        for (int i = 1; i <= 4; ++i) v.push_back(Item(i));
        if (v.size()) v.push_back(v[0]);             // full: grows while copying its own element
        put(ids(v));
    } else if (kind == "move only") {
        SmallVector<std::unique_ptr<int>, 2> v;
        for (int i = 1; i <= 5; ++i) v.push_back(std::make_unique<int>(i));
        auto sum = [](auto& s) { int t = 0; for (std::size_t i = 0; i < s.size(); ++i) t += *s[i]; return t; };
        put(gym::dump(sum(v)));
        auto w = std::move(v);
        put(gym::dump(sum(w)));
    } else {
        struct Shifted { alignas(64) char first; SmallVector<Wide, 2> v; } shifted;   // no alignment by luck
        auto& v = shifted.v;
        auto aligned = [&] { return v.size() && reinterpret_cast<std::uintptr_t>(&v[0]) % 64 == 0; };
        v.push_back(Wide(1));
        put(gym::dump(aligned()));
        for (int i = 0; i < 20; ++i) v.push_back(Wide(i));
        put(gym::dump(aligned()));
    }
    return out + "]";
}

int main() {
    return gym::serve([](const gym::Json& args) {
        auto kind = gym::as<std::string>(args[0]);
        auto n = gym::as<int>(args[1]);
        alive = copies = moves = 0;
        return gym::timed([&] {
            std::string result;
            if (kind == "many") {
                Items v = filled(n);
                long long sum = 0;
                for (std::size_t i = 0; i < v.size(); ++i) sum += v[i].id;
                result = gym::dump(sum);
            } else {
                result = check(kind);
            }
            return gym::Raw{"[" + result + "," + gym::dump(alive) + "]"};
        });
    });
}
```

### Editorial
`data_` always points at the elements, inline or on the heap, so indexing and `push_back` don't care which. Only three helpers know the difference. `grow` moves the elements into raw memory with `std::uninitialized_move`, then destroys the moved-from originals: they are still objects. `take` hands over a heap block or moves inline elements one at a time. `clear_and_free` returns to the empty inline state, so the object can be reused.

The compiler-generated copy or move would be badly wrong here: it would copy `data_`, which in a small vector points **into the source object**. That is the classic bug of this design, and the reason `std::memcpy` can't move such a type either.

`push_back` takes its argument by value, which makes `v.push_back(v[0])` safe on a full vector: the copy exists before `grow` moves the originals away. With a `const T&` parameter, the reference would dangle after growth.

Copy assignment builds the copy first and swaps it in, so a throwing copy leaves the target as it was. One thing is left out: if a copy constructor throws halfway through `SmallVector(const SmallVector&)`, its destructor never runs and the elements built so far leak. `std::uninitialized_copy` cleans up its own part, and a real implementation also frees the block.

## unique_ptr, shared_ptr and weak_ptr
id: cpp_smart_pointers
minutes: 10
summary: Own heap objects with unique_ptr, share them with shared_ptr, break cycles with weak_ptr, and pass them correctly.
concepts: unique_ptr, make_unique, shared_ptr, weak_ptr, ownership, raw pointers as observers

```cpp
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <utility>
#include <vector>

struct Node {
    std::string name;
    std::vector<std::unique_ptr<Node>> children;   // a node owns its children
    Node* parent = nullptr;                        // a raw pointer observes, never owns
    explicit Node(std::string n) : name(std::move(n)) {}

    Node& add(std::string n) {
        children.push_back(std::make_unique<Node>(std::move(n)));
        children.back()->parent = this;
        return *children.back();
    }
};

int depth(const Node& n) {                         // takes a reference: doesn't care who owns it
    int d = 0;
    for (const Node* p = n.parent; p != nullptr; p = p->parent) ++d;
    return d;
}

struct Session;
struct Server { std::vector<std::shared_ptr<Session>> sessions; };
struct Session { std::weak_ptr<Server> server; };   // weak: doesn't keep the server alive

int main() {
    auto root = std::make_unique<Node>("/");       // unique_ptr<Node>: one owner
    Node& etc = root->add("etc");
    Node& hosts = etc.add("hosts");
    assert(depth(hosts) == 2 && hosts.parent->name == "etc");

    std::unique_ptr<Node> moved = std::move(root);  // ownership moves; copying doesn't compile
    assert(root == nullptr && moved->children.size() == 1);
    moved->children.clear();                        // destroys etc and hosts, recursively

    auto server = std::make_shared<Server>();       // shared_ptr: counted owners
    auto s = std::make_shared<Session>();
    s->server = server;
    server->sessions.push_back(s);
    assert(server.use_count() == 1 && s.use_count() == 2);

    if (auto srv = s->server.lock()) {              // weak -> shared, if still alive
        assert(srv->sessions.size() == 1);
    }
    server.reset();                                 // the last owner goes: Server is destroyed
    assert(s->server.expired() && s.use_count() == 1);
    std::cout << moved->name << '\n';
}
```

The program prints `/`.

| Pointer | Owns | Copy | Use for |
|---|---|---|---|
| `std::unique_ptr<T>` | exclusively | no, only move | the default owner of a heap object: tree nodes, polymorphic objects, pimpl |
| `std::shared_ptr<T>` | jointly, reference counted | yes (atomic count) | an object whose lifetime no single owner decides: a cache entry handed to several requests |
| `std::weak_ptr<T>` | no | yes | a back-reference that must not keep its target alive; break `shared_ptr` cycles |
| `T*` or `T&` | no | yes | observing an object someone else owns |

Create them with `std::make_unique` and `std::make_shared`, never with a bare `new`. The owner's destructor frees the object, on every path, including exceptions.

**Cycles leak.** If `Session` held a `shared_ptr<Server>` while the server holds the session, neither count reaches zero and both live forever. One side of every cycle must be `weak_ptr`, or a raw pointer when the lifetime is obvious, like the `parent` pointer in a tree whose parents own their children.

**Passing them.** A function that only uses the object takes `T&` or `const T&` (or `T*` if it may be null), not a smart pointer. Take `std::unique_ptr<T>` by value only to take ownership, and `const std::shared_ptr<T>&` only when the function might copy it. Copying a `shared_ptr` costs an atomic increment and decrement.

Destroying a long chain of `unique_ptr` (a 10⁶-node linked list) recurses once per node and can overflow the stack; tear such structures down with a loop.

## Count words by prefix with a trie
id: prefix_counts
difficulty: medium
minutes: 22
concepts: unique_ptr, std::array, tries, ownership

An autocomplete box shows how many known words start with what the user typed. Insert every word of `words` (lowercase `a`–`z`, possibly repeated: count each insertion) into a trie, then return, for each query, how many inserted words start with it. The empty prefix matches every word.

`words = {"car", "cart", "care", "cat", "car"}`, `queries = {"car", "ca", "cb", "", "carts"}` gives `{4, 5, 0, 5, 0}`.

The grader inserts 200 000 words and runs 200 000 queries, so sorting or scanning all words per query is too slow. Own each node with `std::unique_ptr`.

### Hints
- `struct Node { int count = 0; std::array<std::unique_ptr<Node>, 26> next; };` where `count` is how many words pass through the node.
- Insert: walk from the root, `if (!n->next[c]) n->next[c] = std::make_unique<Node>();`, increment `count` on every node you visit.
- Query: walk the prefix through `.get()` pointers; a missing child means 0.

### Starter
```cpp
#include <string>
#include <vector>

std::vector<int> solve(const std::vector<std::string>& words, const std::vector<std::string>& queries) {
    return {};
}
```

### Solution
```cpp
#include <array>
#include <memory>
#include <string>
#include <vector>

struct Node {
    int count = 0;
    std::array<std::unique_ptr<Node>, 26> next;
};

std::vector<int> solve(const std::vector<std::string>& words, const std::vector<std::string>& queries) {
    Node root;
    for (const auto& w : words) {
        Node* n = &root;
        ++n->count;
        for (char ch : w) {
            auto& child = n->next[ch - 'a'];
            if (!child) child = std::make_unique<Node>();
            n = child.get();
            ++n->count;
        }
    }
    std::vector<int> out;
    out.reserve(queries.size());
    for (const auto& q : queries) {
        const Node* n = &root;
        for (char ch : q) {
            n = n->next[ch - 'a'].get();
            if (!n) break;
        }
        out.push_back(n ? n->count : 0);
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(words, queries):
    counts = {}
    for w in words:
        for i in range(len(w) + 1):
            counts[w[:i]] = counts.get(w[:i], 0) + 1
    return [counts.get(q, 0) for q in queries]


def rand_words(rng, n, alpha, lo, hi):
    return ["".join(rng.choice(alpha) for _ in range(rng.randrange(lo, hi))) for _ in range(n)]


def big():
    rng = random.Random(6)
    words = rand_words(rng, 200_000, "abcdefgh", 1, 12)
    queries = [w[:rng.randrange(0, len(w) + 1)] for w in rng.sample(words, 150_000)] + rand_words(rng, 50_000, "abcdefgh", 1, 7)
    return {"words": words, "queries": queries}


def extra():
    rng = random.Random(1)
    out = []
    for _ in range(4):
        words = rand_words(rng, 30, "abc", 0, 5)
        out.append({"words": words, "queries": rand_words(rng, 30, "abc", 0, 4)})
    return out + [{**big(), "_name": "200k words, 200k queries"}]

CASES = [
        [["car", "cart", "care", "cat", "car"], ["car", "ca", "cb", "", "carts"]],
        [[], ["", "a"]],
        [[""], ["", "a"]],
        [["z" * 50, "zz"], ["z", "z" * 50, "z" * 51]],
]


def cases():
    return [dict(zip(['words', 'queries'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='prefix_counts', title='Count words by prefix with a trie', difficulty='medium',
                   summary='unique_ptr, std::array, tries, ownership', params=['words', 'queries'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto words = gym::as<std::vector<std::string>>(args[0]);
        auto queries = gym::as<std::vector<std::string>>(args[1]);
        return gym::timed([&] { return solve(words, queries); });
    });
}
```

### Editorial
Each node owns its children through `unique_ptr`, so destroying the root frees the whole trie with no `delete` anywhere, and the walk uses plain `Node*` observers obtained with `.get()`. Storing a count on every node makes a query O(length of the prefix), independent of how many words share it. `std::array<std::unique_ptr<Node>, 26>` costs 208 bytes per node; for large alphabets or sparse tries use a sorted `std::vector<std::pair<char, std::unique_ptr<Node>>>` or one flat `std::vector<Node>` with integer child indices, which is also kinder to the cache. Words are at most a few dozen letters, so the recursive destruction of the chain of `unique_ptr`s stays shallow.

# 12 · Polymorphism: interfaces, variants and callbacks
Three ways to choose behavior at run time: virtual functions, std::variant and stored callables.

## Virtual functions and interfaces
id: cpp_inheritance
minutes: 11
summary: Inheritance, virtual and override, abstract interfaces, virtual destructors, owning polymorphic objects and slicing.
concepts: inheritance, virtual, override, pure virtual, abstract class, virtual destructor, slicing, dynamic dispatch

```cpp
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <utility>
#include <vector>

class Sink {                                         // an interface: what every sink can do
public:
    virtual ~Sink() = default;                       // required: deleting through a Sink* must reach the derived destructor
    virtual void write(const std::string& line) = 0; // pure virtual: derived classes must implement it
    virtual std::string name() const { return "sink"; }   // virtual with a default
    int written() const { return count_; }           // not virtual: same for everyone
protected:
    int count_ = 0;                                  // visible to derived classes only
};

class MemorySink : public Sink {
public:
    void write(const std::string& line) override { lines.push_back(line); ++count_; }
    std::string name() const override { return "memory"; }
    std::vector<std::string> lines;
};

class PrefixSink final : public Sink {               // final: no further derivation
public:
    PrefixSink(std::string prefix, Sink& next) : prefix_(std::move(prefix)), next_(next) {}
    void write(const std::string& line) override { next_.write(prefix_ + line); ++count_; }
private:
    std::string prefix_;
    Sink& next_;
};

void log_all(Sink& out, const std::vector<std::string>& lines) {   // works with any Sink
    for (const auto& l : lines) out.write(l);
}

int main() {
    MemorySink mem;
    PrefixSink warn("WARN ", mem);
    log_all(warn, {"disk 91%", "fan slow"});
    assert(mem.lines[1] == "WARN fan slow" && warn.written() == 2 && mem.written() == 2);

    std::vector<std::unique_ptr<Sink>> sinks;        // own polymorphic objects through pointers
    sinks.push_back(std::make_unique<MemorySink>());
    sinks.push_back(std::make_unique<PrefixSink>("> ", mem));
    std::string names;
    for (const auto& s : sinks) names += s->name() + " ";   // dispatch picks the derived override
    assert(names == "memory sink ");

    Sink& base = mem;
    assert(base.name() == "memory");                 // virtual call through a base reference
    if (auto* m = dynamic_cast<MemorySink*>(&base)) assert(m->lines.size() == 2);   // checked downcast

    std::cout << names << '\n';
}                                                    // unique_ptrs delete through Sink*: the virtual destructor runs
```

The program prints `memory sink `.

A class that **derives** from a base (`class MemorySink : public Sink`) has all its members and can be used wherever a `Sink&` or `Sink*` is expected. A **virtual** function is chosen at run time by the object's real type: `s->name()` calls `MemorySink::name` for a memory sink even though `s` is a `Sink*`. Mark every override `override` so a typo in the signature is a compile error instead of a new, unrelated function.

A class with a pure virtual function (`= 0`) is **abstract**: you can't create one, only derive from it. That is how C++ spells "interface".

Rules that prevent the classic bugs:

- A base class used polymorphically needs a `virtual` destructor (or a protected non-virtual one). Without it, `delete` through a base pointer skips the derived destructor.
- Hold polymorphic objects by `unique_ptr<Base>` or reference. Copying a derived object into a `Base` variable **slices** it: only the base part is copied and virtual calls go to the base versions.
- Don't call virtual functions from a constructor or destructor: during construction the object isn't the derived type yet.

A virtual call costs an indirect jump through the object's vtable and blocks inlining; in hot loops over millions of small objects that matters. When the set of types is fixed and known, `std::variant` (later in this chapter) is often simpler and faster.

## Build alert rules behind an interface
id: alert_rules
difficulty: medium
minutes: 22
concepts: abstract classes, virtual functions, unique_ptr, factories, recursion

A monitoring service reads alert rules from config. The interface is fixed:

```cpp
struct Rule {
    virtual ~Rule() = default;
    virtual bool fires(double value) const = 0;
};
```

Write the rule classes and `std::unique_ptr<Rule> make_rule(const std::string& spec)` for these specs (tokens separated by single spaces, numbers may be negative or have decimals):

| Spec | Fires when |
|---|---|
| `above X` | `value > X` |
| `below X` | `value < X` |
| `between A B` | `A <= value <= B` |
| `not SPEC` | the inner rule does not fire; nests, as in `not not above 3` |
| `any SPEC1 or SPEC2` | either rule fires. `SPEC1` is read to its end first (it can be an `any` itself); the next token is `or` |

Specs are well formed. The grader builds every rule once, stores them as `std::unique_ptr<Rule>`, and calls `fires` for each value.

### Hints
- Read the spec with `std::istringstream`: `in >> word >> x`. For `not` and `any`, pass the rest of the stream to a recursive helper `std::unique_ptr<Rule> parse(std::istringstream& in)`.
- `class Not : public Rule { std::unique_ptr<Rule> inner_; ... bool fires(double v) const override { return !inner_->fires(v); } };`

### Starter
```cpp
#include <memory>
#include <string>

struct Rule {
    virtual ~Rule() = default;
    virtual bool fires(double value) const = 0;
};

std::unique_ptr<Rule> make_rule(const std::string& spec) {
    return nullptr;
}
```

### Solution
```cpp
#include <memory>
#include <sstream>
#include <string>

struct Rule {
    virtual ~Rule() = default;
    virtual bool fires(double value) const = 0;
};

class Above : public Rule {
public:
    explicit Above(double x) : x_(x) {}
    bool fires(double v) const override { return v > x_; }
private:
    double x_;
};

class Below : public Rule {
public:
    explicit Below(double x) : x_(x) {}
    bool fires(double v) const override { return v < x_; }
private:
    double x_;
};

class Between : public Rule {
public:
    Between(double a, double b) : a_(a), b_(b) {}
    bool fires(double v) const override { return a_ <= v && v <= b_; }
private:
    double a_, b_;
};

class Not : public Rule {
public:
    explicit Not(std::unique_ptr<Rule> inner) : inner_(std::move(inner)) {}
    bool fires(double v) const override { return !inner_->fires(v); }
private:
    std::unique_ptr<Rule> inner_;
};

class Any : public Rule {
public:
    Any(std::unique_ptr<Rule> a, std::unique_ptr<Rule> b) : a_(std::move(a)), b_(std::move(b)) {}
    bool fires(double v) const override { return a_->fires(v) || b_->fires(v); }
private:
    std::unique_ptr<Rule> a_, b_;
};

std::unique_ptr<Rule> parse(std::istringstream& in) {
    std::string word;
    in >> word;
    double a = 0, b = 0;
    if (word == "above") { in >> a; return std::make_unique<Above>(a); }
    if (word == "below") { in >> a; return std::make_unique<Below>(a); }
    if (word == "between") { in >> a >> b; return std::make_unique<Between>(a, b); }
    if (word == "not") return std::make_unique<Not>(parse(in));
    auto first = parse(in);          // "any": first rule, then "or", then the second
    in >> word;
    return std::make_unique<Any>(std::move(first), parse(in));
}

std::unique_ptr<Rule> make_rule(const std::string& spec) {
    std::istringstream in(spec);
    return parse(in);
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def parse(tokens):
    word = tokens.pop(0)
    if word == "above":
        x = float(tokens.pop(0))
        return lambda v: v > x
    if word == "below":
        x = float(tokens.pop(0))
        return lambda v: v < x
    if word == "between":
        a, b = float(tokens.pop(0)), float(tokens.pop(0))
        return lambda v: a <= v <= b
    if word == "not":
        inner = parse(tokens)
        return lambda v: not inner(v)
    first = parse(tokens)
    tokens.pop(0)
    second = parse(tokens)
    return lambda v: first(v) or second(v)


def reference(specs, values):
    rules = [parse(s.split(" ")) for s in specs]
    return [[r(v) for v in values] for r in rules]


VALUES = [-5, -0.5, 0, 0.25, 9.99, 10, 10.01, 50, 89.5, 90, 90.5, 1000]

CASES = [
        [["above 90", "below 10", "between 10 90"], VALUES],
        [["not above 90", "not not above 3", "not between 0 0.25"], VALUES],
        [["any below 0 or above 90", "any between 10 10 or not below 50", "not any above 1 or below -1"], VALUES],
        [["any not any above 5 or below 0 or between 0.25 0.25"], VALUES],
        [["between -1.5 -0.5", "above -0.5"], VALUES],
        [["above 0"], []],
]


def cases():
    return [dict(zip(['specs', 'values'], c)) for c in CASES]


def build():
    return Problem(slug='alert_rules', title='Build alert rules behind an interface', difficulty='medium',
                   summary='abstract classes, virtual functions, unique_ptr, factories, recursion',
                   params=['specs', 'values'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto specs = gym::as<std::vector<std::string>>(args[0]);
        auto values = gym::as<std::vector<double>>(args[1]);
        return gym::timed([&] {
            std::vector<std::unique_ptr<Rule>> rules;
            for (const auto& s : specs) rules.push_back(make_rule(s));
            std::vector<std::vector<bool>> out;
            for (const auto& r : rules) {
                std::vector<bool> row;
                for (double v : values) row.push_back(r->fires(v));
                out.push_back(row);
            }
            return out;
        });
    });
}
```

### Editorial
The interface hides five classes behind one virtual call, and the composite rules (`Not`, `Any`) own their children through `unique_ptr<Rule>`, so a rule tree is freed by destroying its root. The parser is recursive descent in its smallest form: each call consumes exactly the tokens of one rule from a shared stream, so `not` and `any` just call it again. Because `Rule` has a virtual destructor, deleting a `Not` through `unique_ptr<Rule>` runs `Not`'s destructor, which destroys the inner rule; without it the inner rules would leak. In `any not any above 5 or below 0 or between 0.25 0.25`, the inner `any` consumes the first `or` while the outer one is still reading its `SPEC1`, so no lookahead is needed.

## Deleting through a base pointer
id: cpp_virtual_destructors
minutes: 6
summary: Why an interface needs a virtual destructor, what is skipped without one, and what it costs.
concepts: virtual destructor, undefined behavior, interfaces, unique_ptr, final

```cpp
#include <iostream>
#include <memory>
#include <string>
#include <utility>
#include <vector>

std::string log_text;

class Task {
public:
    virtual ~Task() = default;                       // deleting through Task* runs the derived destructor
    virtual void run() = 0;
};

class TempFile final : public Task {
public:
    explicit TempFile(std::string name) : name_(std::move(name)) {}
    ~TempFile() override { log_text += "remove " + name_ + "; "; }   // cleanup that must happen
    void run() override { log_text += "write " + name_ + "; "; }

private:
    std::string name_;                               // also needs destroying
};

int main() {
    std::vector<std::unique_ptr<Task>> tasks;
    tasks.push_back(std::make_unique<TempFile>("a.tmp"));
    tasks[0]->run();
    tasks.clear();                                   // delete through Task*
    std::cout << log_text << '\n';
}
```

The program prints `write a.tmp; remove a.tmp; `.

`delete p` runs the destructor of the type the compiler knows, unless that destructor is `virtual`. If `p` is a `Task*` and `~Task` isn't virtual, deleting a `TempFile` through it is undefined behavior. What usually happens is that only `~Task` runs: the file stays, `name_` leaks, and nothing crashes. `std::unique_ptr<Task>` calls `delete` on a `Task*`, so it has the same problem.

`std::shared_ptr<Task>` made by `std::make_shared<TempFile>` remembers how to destroy the original type and works even without `virtual`. That hides the bug until someone switches to `unique_ptr`.

The rule from the Core Guidelines (C.35): a base class destructor is either **public and virtual**, or **protected and non-virtual** (then nobody can delete through the base at all). A class with other virtual functions already has a pointer to its virtual table, so a virtual destructor adds no size.

Declaring any destructor, even `= default`, stops the compiler from generating move operations. In an interface with no data that doesn't matter; in a base class with members, declare the moves too. `-Wall` turns on `-Wdelete-non-virtual-dtor`, but the `delete` inside `unique_ptr` is in a system header, where GCC keeps quiet.

## Fix the bug: the report that never arrives
id: fix_sinks
difficulty: easy
minutes: 10
concepts: debugging, virtual destructor, inheritance, RAII, unique_ptr

A service writes its log through a `Sink`. `make_sink(kind, disk)` returns one of two implementations. Both finish their work in the destructor:

- `"buffer"` collects lines in memory and appends them to `disk` when it is destroyed.
- `"count"` counts lines and appends `count=N` to `disk` when it is destroyed.

The caller holds a `std::unique_ptr<Sink>`, writes lines and lets it go. Nothing reaches the disk. Fix the code. `Sink`, `write` and `make_sink` keep their names and signatures.

### Hints
- Which destructor runs when a `std::unique_ptr<Sink>` is destroyed?
- The sanitizer's `new-delete-type-mismatch` says the same thing in numbers: the object was created with one size and deleted with another.

### Starter
```cpp
#include <memory>
#include <string>
#include <vector>

class Sink {
public:
    virtual void write(const std::string& line) = 0;
};

class BufferSink : public Sink {
public:
    explicit BufferSink(std::vector<std::string>& disk) : disk_(disk) {}
    ~BufferSink() { disk_.insert(disk_.end(), lines_.begin(), lines_.end()); }
    void write(const std::string& line) override { lines_.push_back(line); }

private:
    std::vector<std::string>& disk_;
    std::vector<std::string> lines_;
};

class CountSink : public Sink {
public:
    explicit CountSink(std::vector<std::string>& disk) : disk_(disk) {}
    ~CountSink() { disk_.push_back("count=" + std::to_string(count_)); }
    void write(const std::string&) override { ++count_; }

private:
    std::vector<std::string>& disk_;
    int count_ = 0;
};

std::unique_ptr<Sink> make_sink(const std::string& kind, std::vector<std::string>& disk) {
    if (kind == "buffer") return std::make_unique<BufferSink>(disk);
    return std::make_unique<CountSink>(disk);
}
```

### Solution
```cpp
#include <memory>
#include <string>
#include <vector>

class Sink {
public:
    virtual ~Sink() = default;
    virtual void write(const std::string& line) = 0;
};

class BufferSink : public Sink {
public:
    explicit BufferSink(std::vector<std::string>& disk) : disk_(disk) {}
    ~BufferSink() override { disk_.insert(disk_.end(), lines_.begin(), lines_.end()); }
    void write(const std::string& line) override { lines_.push_back(line); }

private:
    std::vector<std::string>& disk_;
    std::vector<std::string> lines_;
};

class CountSink : public Sink {
public:
    explicit CountSink(std::vector<std::string>& disk) : disk_(disk) {}
    ~CountSink() override { disk_.push_back("count=" + std::to_string(count_)); }
    void write(const std::string&) override { ++count_; }

private:
    std::vector<std::string>& disk_;
    int count_ = 0;
};

std::unique_ptr<Sink> make_sink(const std::string& kind, std::vector<std::string>& disk) {
    if (kind == "buffer") return std::make_unique<BufferSink>(disk);
    return std::make_unique<CountSink>(disk);
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(jobs):
    disk = []
    for kind, lines in jobs:
        disk += [f"during:{len(disk)}"]  # nothing may be written before the sink is destroyed
        disk += lines if kind == "buffer" else [f"count={len(lines)}"]
    return disk


CASES = [
    [["buffer", ["start", "a line longer than the small-string buffer"]]],
    [["count", ["a", "b", "c"]]],
    [["count", []], ["buffer", []], ["buffer", ["x"]], ["count", ["y"]]],
    [],
    [["buffer", [f"line {i}" for i in range(500)]], ["count", ["z"] * 500]],
]


def cases():
    return [{"jobs": j} for j in CASES]


def build():
    return Problem(slug="fix_sinks", title="Fix the bug: the report that never arrives", difficulty="easy",
                   summary="debugging, virtual destructor, inheritance, RAII, unique_ptr", params=["jobs"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto jobs = gym::as<std::vector<std::pair<std::string, std::vector<std::string>>>>(args[0]);
        return gym::timed([&] {
            std::vector<std::string> disk;
            for (const auto& [kind, lines] : jobs) {
                std::unique_ptr<Sink> sink = make_sink(kind, disk);
                for (const std::string& line : lines) sink->write(line);
                disk.push_back("during:" + std::to_string(disk.size()));
                sink.reset();
            }
            return disk;
        });
    });
}
```

### Editorial
One line fixes it: `virtual ~Sink() = default;`. The derived destructors were correct all along; they just never ran, because `unique_ptr<Sink>` deletes a `Sink*` and `~Sink` was the implicit, non-virtual one. The derived classes' `lines_` leaked as well.

Writing `~BufferSink() override` is worth the word: it makes the compiler reject the class if the base destructor isn't virtual, so this bug can't come back. The other tempting fix, returning `std::shared_ptr<Sink>` from `make_shared<BufferSink>`, works by accident of how `shared_ptr` stores its deleter and changes the ownership the signature promises.

Real sinks rarely do their only write in a destructor, because a destructor can't report failure: it must not throw. Offer a `flush()` that can, and keep the destructor as the last resort.

## Closed sets of types with std::variant
id: cpp_variant
minutes: 9
summary: Model "one of these types" with std::variant, handle every case with std::visit, and compare it with virtual functions.
concepts: std::variant, std::visit, std::holds_alternative, std::get_if, overloaded lambdas, enum class

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <type_traits>
#include <variant>
#include <vector>

enum class Side { buy, sell };                         // scoped enum: Side::buy, no implicit int

struct Limit  { Side side; long long price; int qty; };
struct Market { Side side; int qty; };
struct Cancel { long long id; };
using Command = std::variant<Limit, Market, Cancel>;   // holds exactly one of the three

template <class... F> struct overloaded : F... { using F::operator()...; };   // one lambda per type

std::string describe(const Command& c) {
    return std::visit(overloaded{
        [](const Limit& l)  { return "limit " + std::to_string(l.qty) + " @ " + std::to_string(l.price); },
        [](const Market& m) { return "market " + std::to_string(m.qty); },
        [](const Cancel& x) { return "cancel " + std::to_string(x.id); },
    }, c);                                             // forgetting a type is a compile error
}

int main() {
    std::vector<Command> cmds{Limit{Side::buy, 101, 5}, Market{Side::sell, 3}, Cancel{42}};
    assert(describe(cmds[0]) == "limit 5 @ 101" && describe(cmds[2]) == "cancel 42");

    int shares = 0;
    for (const auto& c : cmds) {
        std::visit([&](const auto& x) {                // a generic lambda; branch on the type
            using T = std::decay_t<decltype(x)>;
            if constexpr (!std::is_same_v<T, Cancel>) shares += x.qty;
        }, c);
    }
    assert(shares == 8);

    Command c = Cancel{7};
    assert(std::holds_alternative<Cancel>(c) && c.index() == 2);
    if (auto* m = std::get_if<Market>(&c)) assert(false && m);   // null: c holds a Cancel
    c = Market{Side::buy, 1};                          // assigning switches the active type
    assert(std::get<Market>(c).qty == 1);              // std::get throws std::bad_variant_access on a mismatch
    std::cout << describe(c) << '\n';
}
```

The program prints `market 1`.

A `std::variant<A, B, C>` stores one value of one of the listed types, inline, with no heap allocation, plus a small index saying which. `std::visit` calls the function for whichever type is active; with the `overloaded` helper you write one lambda per type, and the compiler refuses to compile if a type has no handler. That is the main reason to choose a variant for messages, commands, tokens and AST nodes: adding a new type turns every place that must handle it into a compile error.

**Variant or virtual functions?**

| | `std::variant` | base class + `virtual` |
|---|---|---|
| set of types | closed, listed in one place | open: anyone can add a derived class |
| adding an operation | easy: one new `visit` | every class gets a new virtual function |
| adding a type | every `visit` must handle it | one new class |
| storage | by value, contiguous in a vector | usually `unique_ptr` per object |

`enum class` gives scoped, strongly typed constants: `Side::buy` doesn't convert to `int` by accident, and two enums can both have a `none` value without clashing. Use `static_cast<int>(side)` when you really need the number.

## Apply ledger events with std::visit
id: ledger_balance
difficulty: medium
minutes: 18
concepts: std::variant, std::visit, std::map, overloaded lambdas

A payments service replays its event log to rebuild balances. The event types are fixed:

```cpp
struct Deposit  { std::string account; long long cents; };
struct Withdraw { std::string account; long long cents; };
struct Transfer { std::string from, to; long long cents; };
using Event = std::variant<Deposit, Withdraw, Transfer>;
```

Write `std::pair<int, std::vector<std::pair<std::string, long long>>> solve(const std::vector<Event>& events)`. Apply the events in order, starting from zero balances:

- A deposit always succeeds.
- A withdrawal or transfer succeeds only if the source balance is at least `cents`; otherwise it is **rejected** and changes nothing. A transfer to the same account succeeds or fails the same way and leaves the balance unchanged.

Return the number of rejected events and the final balance of every account named in any event (rejected ones included), sorted by account name. Amounts are positive and balances fit in `long long`.

### Hints
- `std::map<std::string, long long>` keeps accounts sorted; `bal[name]` creates a zero entry, which is exactly "named in any event".
- `std::visit(overloaded{[&](const Deposit& d) {...}, [&](const Withdraw& w) {...}, [&](const Transfer& t) {...}}, e)` with the `overloaded` helper from the lesson.

### Starter
```cpp
#include <string>
#include <utility>
#include <variant>
#include <vector>

struct Deposit  { std::string account; long long cents; };
struct Withdraw { std::string account; long long cents; };
struct Transfer { std::string from, to; long long cents; };
using Event = std::variant<Deposit, Withdraw, Transfer>;

std::pair<int, std::vector<std::pair<std::string, long long>>> solve(const std::vector<Event>& events) {
    return {};
}
```

### Solution
```cpp
#include <map>
#include <string>
#include <utility>
#include <variant>
#include <vector>

struct Deposit  { std::string account; long long cents; };
struct Withdraw { std::string account; long long cents; };
struct Transfer { std::string from, to; long long cents; };
using Event = std::variant<Deposit, Withdraw, Transfer>;

template <class... F> struct overloaded : F... { using F::operator()...; };

std::pair<int, std::vector<std::pair<std::string, long long>>> solve(const std::vector<Event>& events) {
    std::map<std::string, long long> bal;
    int rejected = 0;
    for (const Event& e : events) {
        std::visit(overloaded{
            [&](const Deposit& d) { bal[d.account] += d.cents; },
            [&](const Withdraw& w) {
                long long& b = bal[w.account];
                if (b < w.cents) ++rejected;
                else b -= w.cents;
            },
            [&](const Transfer& t) {
                long long& to = bal[t.to];
                long long& from = bal[t.from];       // map references stay valid across inserts
                if (from < t.cents) { ++rejected; return; }
                from -= t.cents;
                to += t.cents;
            },
        }, e);
    }
    return {rejected, {bal.begin(), bal.end()}};
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(events):
    bal, rejected = {}, 0
    for e in events:
        if e[0] == "deposit":
            bal[e[1]] = bal.get(e[1], 0) + e[2]
        elif e[0] == "withdraw":
            b = bal.setdefault(e[1], 0)
            if b < e[2]:
                rejected += 1
            else:
                bal[e[1]] = b - e[2]
        else:
            bal.setdefault(e[2], 0)
            b = bal.setdefault(e[1], 0)
            if b < e[3]:
                rejected += 1
            else:
                bal[e[1]] -= e[3]
                bal[e[2]] += e[3]
    return [rejected, [[k, bal[k]] for k in sorted(bal)]]


def rand_events(seed, n):
    rng = random.Random(seed)
    names = ["alice", "bob", "carol", "dave", "Eve", "bob2"]
    out = []
    for _ in range(n):
        kind = rng.choice(["deposit", "withdraw", "transfer", "transfer"])
        if kind == "transfer":
            out.append([kind, rng.choice(names), rng.choice(names), rng.randrange(1, 500)])
        else:
            out.append([kind, rng.choice(names), rng.randrange(1, 500)])
    return out


def extra():
    return [{"events": rand_events(s, 80)} for s in range(4)]

CASES = [
        [[["deposit", "a", 100], ["withdraw", "a", 30], ["transfer", "a", "b", 50], ["withdraw", "b", 60]]],
        [[["withdraw", "z", 1], ["transfer", "x", "y", 5]]],
        [[["deposit", "a", 10], ["transfer", "a", "a", 10], ["transfer", "a", "a", 11]]],
        [[]],
        [[["deposit", "b", 4000000000000000000], ["deposit", "a", 1], ["transfer", "b", "a", 4000000000000000000]]],
]


def cases():
    return [dict(zip(['events'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='ledger_balance', title='Apply ledger events with std::visit', difficulty='medium',
                   summary='std::variant, std::visit, std::map, overloaded lambdas', params=['events'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto raw = gym::as<gym::Json>(args[0]);
        std::vector<Event> events;
        for (const gym::Json& e : raw.items) {
            auto kind = gym::as<std::string>(e.items[0]);
            if (kind == "deposit") events.push_back(Deposit{gym::as<std::string>(e.items[1]), gym::as<long long>(e.items[2])});
            else if (kind == "withdraw") events.push_back(Withdraw{gym::as<std::string>(e.items[1]), gym::as<long long>(e.items[2])});
            else events.push_back(Transfer{gym::as<std::string>(e.items[1]), gym::as<std::string>(e.items[2]),
                                           gym::as<long long>(e.items[3])});
        }
        return gym::timed([&] { return solve(events); });
    });
}
```

### Editorial
`std::visit` with one lambda per alternative makes the replay a direct transcription of the rules, and if someone adds a `Refund` event, this function stops compiling until it handles it. `std::map` gives the sorted output for free and its `operator[]` registers every account the moment it is named. Taking two references into a `std::map` is safe even though the second `operator[]` may insert: map nodes never move. The same code with `std::unordered_map` would also be fine for references (nodes don't move there either), but with a `std::vector` of accounts the second insert could reallocate and leave the first reference dangling.

## Callables, std::function and callbacks
id: cpp_callables
minutes: 9
summary: Function pointers, lambdas, function objects, std::function, std::invoke and the lifetime rules for stored callbacks.
concepts: lambdas, std::function, function objects, callbacks, std::invoke, mutable

```cpp
#include <cassert>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>

int twice(int x) { return 2 * x; }

struct Scale {                                   // a function object: a class with operator()
    int k;
    int operator()(int x) const { return k * x; }
};

int apply(const std::function<int(int)>& f, int x) { return f(x); }   // any callable int(int)

template <class F>
int apply_fast(F&& f, int x) { return std::invoke(f, x); }            // no type erasure

int main() {
    int (*fp)(int) = &twice;                     // a plain function pointer
    auto add = [](int a, int b) { return a + b; };
    int base = 10;
    auto plus_base = [base](int x) { return x + base; };
    assert(fp(4) == 8 && add(2, 3) == 5 && plus_base(1) == 11 && Scale{3}(5) == 15);

    std::vector<std::function<int(int)>> steps{twice, Scale{3}, plus_base, [](int x) { return -x; }};
    int v = 1;
    for (const auto& f : steps) v = f(v);        // 1 -> 2 -> 6 -> 16 -> -16
    assert(v == -16 && apply(Scale{2}, 21) == 42 && apply_fast(twice, 5) == 10);

    auto counter = [n = 0]() mutable { return ++n; };   // init-capture; mutable lets it change its copy
    counter(); counter();
    assert(counter() == 3);

    std::map<std::string, std::function<double(double, double)>> ops{
        {"+", std::plus<>()}, {"*", std::multiplies<>()}, {"max", [](double a, double b) { return a > b ? a : b; }}};
    assert(ops["*"](3, 4) == 12 && ops.at("max")(2, 7) == 7);

    std::function<void()> empty;
    assert(!empty);                              // calling it would throw std::bad_function_call

    auto data = std::make_shared<std::vector<int>>(3, 1);
    std::function<int()> later = [data] { return static_cast<int>(data->size()); };   // shares ownership
    data.reset();
    std::cout << later() << ' ' << v << '\n';    // still safe: the lambda keeps the vector alive
}
```

The program prints `3 -16`.

Everything you can call with `f(args)` is a **callable**: functions, function pointers, lambdas and objects with `operator()`. A lambda is shorthand for a small class whose members are the captures. Each lambda has its own unnamed type, so store one in `auto`, pass it to a template (`F&& f`, as the standard algorithms do), or erase its type with `std::function<R(Args...)>`.

| Use | When |
|---|---|
| template parameter `F` | the callable is used right away (algorithms, `apply_fast`): inlined, zero overhead |
| `std::function<R(Args...)>` | you store callables of different types: callbacks, handlers, a command table |
| function pointer | C APIs, or functions without captures |

`std::function` may allocate and calls through an indirection, so keep it out of the innermost loops. `std::invoke(f, args...)` calls anything callable, including member pointers such as `&Fill::price`.

**Stored callbacks outlive the scope that created them.** Capture by value, move ownership in (`[buf = std::move(buf)]`), or capture a `shared_ptr`. A `[&]` or `[this]` capture in a stored callback dangles once the locals or the object are gone. A lambda's by-value captures are `const` unless the lambda is `mutable`.

## Build an event bus with callbacks
id: event_bus
difficulty: hard
minutes: 25
concepts: std::function, callbacks, unordered_map, iterator invalidation, re-entrancy

Services inside one process talk through an event bus. Implement `class EventBus`:

- `int subscribe(const std::string& topic, std::function<void(const std::string&)> handler)`: returns a new id, starting at 1 and counting up.
- `bool unsubscribe(int id)`: `true` if the id was subscribed, `false` otherwise (unknown or already removed).
- `int publish(const std::string& topic, const std::string& payload)`: call every handler of `topic` with `payload`, in subscription order, and return how many were called.

Handlers may call `subscribe` and `unsubscribe` while `publish` is running:

- A handler unsubscribed during a publish, and not yet called, is **not** called.
- A handler subscribed during a publish is **not** called by that publish.
- A handler may unsubscribe itself and keep running, so its captured variables must stay valid until it returns.

The grader's handlers log their calls and some unsubscribe other handlers or themselves, or subscribe new ones. It also runs 200 000 subscriptions on 2000 topics with 100 000 publishes and 100 000 unsubscribes, so `unsubscribe` and `publish` must not scan every subscription.

### Hints
- `std::unordered_map<std::string, std::vector<int>> topics_` lists ids in order; `std::unordered_map<int, Sub> subs_` holds each handler and its topic.
- Iterating the topic's vector while a handler subscribes would invalidate it. Copy the id list before calling handlers, and check that each id is still in `subs_` before calling it.
- Unsubscribe only erases from `subs_`; drop stale ids from the topic list lazily, when it has grown to twice the live count.

### Starter
```cpp
#include <functional>
#include <string>

class EventBus {
public:
    int subscribe(const std::string& topic, std::function<void(const std::string&)> handler) { return 0; }
    bool unsubscribe(int id) { return false; }
    int publish(const std::string& topic, const std::string& payload) { return 0; }
};
```

### Solution
```cpp
#include <functional>
#include <string>
#include <unordered_map>
#include <vector>

class EventBus {
public:
    int subscribe(const std::string& topic, std::function<void(const std::string&)> handler) {
        int id = next_++;
        subs_.emplace(id, Sub{topic, std::move(handler)});
        auto& t = topics_[topic];
        t.ids.push_back(id);
        ++t.live;
        return id;
    }

    bool unsubscribe(int id) {
        auto it = subs_.find(id);
        if (it == subs_.end()) return false;
        --topics_[it->second.topic].live;
        subs_.erase(it);
        return true;
    }

    int publish(const std::string& topic, const std::string& payload) {
        auto t = topics_.find(topic);
        if (t == topics_.end()) return 0;
        compact(t->second);
        std::vector<int> ids = t->second.ids;   // handlers may subscribe and change the list
        int called = 0;
        for (int id : ids) {
            auto s = subs_.find(id);
            if (s == subs_.end()) continue;    // unsubscribed meanwhile
            auto handler = s->second.handler;  // a copy: the handler may unsubscribe itself
            handler(payload);
            ++called;
        }
        return called;
    }

private:
    struct Sub {
        std::string topic;
        std::function<void(const std::string&)> handler;
    };
    struct Topic {
        std::vector<int> ids;
        long long live = 0;
    };

    void compact(Topic& t) {
        if (t.ids.size() < 2 * static_cast<std::size_t>(t.live) + 8) return;
        std::vector<int> kept;
        for (int id : t.ids) if (subs_.count(id)) kept.push_back(id);
        t.ids = std::move(kept);
    }

    int next_ = 1;
    std::unordered_map<int, Sub> subs_;
    std::unordered_map<std::string, Topic> topics_;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(ops):
    subs, order, log, out, next_id = {}, {}, [], [], 1

    def unsub(i):
        if i in subs:
            del subs[i]
            return True
        return False

    for op in ops:
        if op[0] == "sub":
            _, topic, action, arg = op
            i = next_id
            next_id += 1
            subs[i] = (topic, action, arg)
            order.setdefault(topic, []).append(i)
            out.append(i)
        elif op[0] == "unsub":
            out.append(unsub(op[1]))
        else:
            _, topic, payload = op
            called = 0
            for i in list(order.get(topic, [])):
                if i not in subs:
                    continue
                _, action, arg = subs[i]
                if action != "quiet":
                    log.append(f"{i}:{payload}")
                called += 1
                if action == "unsub":
                    unsub(arg)
                elif action == "sub":
                    j = next_id
                    next_id += 1
                    subs[j] = (arg, "log", 0)
                    order.setdefault(arg, []).append(j)
            out.append(called)
    return [out, log]


def big(n=200_000):
    rng = random.Random(3)
    ops = [["sub", f"t{rng.randrange(2000)}", "quiet", 0] for _ in range(n)]
    ids = list(range(1, n + 1))
    rng.shuffle(ids)
    for k in range(n):
        ops.append(["unsub", ids[k // 2]] if k % 2 else ["pub", f"t{rng.randrange(2000)}", "x"])
    return {"ops": ops}


def extra():
    rng = random.Random(8)
    out = []
    for _ in range(4):
        ops = []
        for _ in range(60):
            r = rng.random()
            if r < 0.4:
                act = rng.choice(["log", "log", "unsub", "sub"])
                arg = rng.randrange(1, 30) if act == "unsub" else (rng.choice("ab") if act == "sub" else 0)
                ops.append(["sub", rng.choice("ab"), act, arg])
            elif r < 0.6:
                ops.append(["unsub", rng.randrange(0, 30)])
            else:
                ops.append(["pub", rng.choice("abc"), str(rng.randrange(100))])
        out.append({"ops": ops})
    return out

CASES = [
        [[["sub", "a", "log", 0], ["sub", "a", "log", 0], ["sub", "b", "log", 0], ["pub", "a", "p1"], ["unsub", 1],
          ["unsub", 1], ["pub", "a", "p2"], ["pub", "zz", "p3"], ["unsub", 99]]],
        [[["sub", "a", "unsub", 2], ["sub", "a", "log", 0], ["sub", "a", "log", 0], ["pub", "a", "x"], ["pub", "a", "y"]]],
        [[["sub", "a", "unsub", 1], ["sub", "a", "log", 0], ["pub", "a", "x"], ["pub", "a", "y"]]],
        [[["sub", "a", "sub", "a"], ["pub", "a", "x"], ["pub", "a", "y"]]],
        [[["sub", "a", "log", 0], ["sub", "a", "unsub", 1], ["pub", "a", "x"], ["pub", "a", "y"]]],
]


def cases():
    return [dict(zip(['ops'], c)) for c in CASES] + extra() + [{**big(100_000), "_name": "100k subscriptions, 50k publishes"}]


def build():
    return Problem(slug='event_bus', title='Build an event bus with callbacks', difficulty='hard',
                   summary='std::function, callbacks, unordered_map, iterator invalidation, re-entrancy', params=['ops'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto ops = gym::as<gym::Json>(args[0]);
        return gym::timed([&] {
            EventBus bus;
            std::vector<std::string> log;
            std::string out = "[";
            auto put = [&](const std::string& v) { out += (out.size() > 1 ? "," : "") + v; };
            int next_id = 1;
            auto subscribe = [&](const std::string& topic, const std::string& action, const gym::Json& arg) {
                int expect = next_id++;
                std::function<void(const std::string&)> h;
                if (action == "unsub") {
                    int target = gym::as<int>(arg);
                    // The captures are read after the call: a bus that destroyed the running handler fails here.
                    h = [&, expect, target](const std::string& p) { bus.unsubscribe(target); log.push_back(std::to_string(expect) + ":" + p); };
                } else if (action == "sub") {
                    std::string t2 = gym::as<std::string>(arg);
                    h = [&, expect, t2](const std::string& p) {
                        int fresh = next_id++;
                        bus.subscribe(t2, [&log, fresh](const std::string& q) { log.push_back(std::to_string(fresh) + ":" + q); });
                        log.push_back(std::to_string(expect) + ":" + p);
                    };
                } else if (action == "quiet") {
                    h = [](const std::string&) {};
                } else {
                    h = [&, expect](const std::string& p) { log.push_back(std::to_string(expect) + ":" + p); };
                }
                return bus.subscribe(topic, std::move(h));
            };
            for (const gym::Json& op : ops.items) {
                auto name = gym::as<std::string>(op.items[0]);
                if (name == "sub") put(gym::dump(subscribe(gym::as<std::string>(op.items[1]), gym::as<std::string>(op.items[2]), op.items[3])));
                else if (name == "unsub") put(gym::dump(bus.unsubscribe(gym::as<int>(op.items[1]))));
                else put(gym::dump(bus.publish(gym::as<std::string>(op.items[1]), gym::as<std::string>(op.items[2]))));
            }
            return gym::Raw{"[" + out + "]," + gym::dump(log) + "]"};
        });
    });
}
```

### Editorial
Two structures, two jobs: `subs_` answers "is this id live, and what is its handler" in O(1), and each topic's id vector keeps subscription order. Publishing iterates a **copy** of the id list, because a handler that subscribes would `push_back` into the vector being iterated and could reallocate it under the loop. Checking `subs_` before each call honors unsubscribes made by earlier handlers, and copying the `std::function` before calling it keeps the handler alive even if it unsubscribes itself (erasing it from `subs_` would otherwise destroy the closure while it runs). Lazy compaction keeps `unsubscribe` O(1) on average while bounding the dead ids each publish walks over.

# 13 · Vocabulary types and zero-copy text
`optional`, `variant` and `string_view` say what a function returns without extra allocations.

## Describe results with types
id: cpp17_views
minutes: 10
summary: string_view, optional, variant as a result-or-error, structured bindings and from_chars.
concepts: C++17, string_view, optional, variant, from_chars, charconv

```cpp
#include <cassert>
#include <charconv>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <variant>
#include <vector>

std::optional<int> to_int(std::string_view s) {
    int value = 0;
    auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), value);
    if (ec != std::errc() || end != s.data() + s.size()) return std::nullopt;   // all consumed?
    return value;
}

enum class ParseError { syntax, bad_tag };
using Fields = std::vector<std::pair<int, std::string_view>>;   // views into the message

std::variant<Fields, ParseError> parse(std::string_view msg) {  // "8=FIX|35=D|" style: tag=value|...
    Fields out;
    while (!msg.empty()) {
        auto bar = msg.find('|');
        if (bar == std::string_view::npos) return ParseError::syntax;
        std::string_view field = msg.substr(0, bar);   // no copy, no allocation
        msg.remove_prefix(bar + 1);
        auto eq = field.find('=');
        if (eq == std::string_view::npos) return ParseError::syntax;
        auto tag = to_int(field.substr(0, eq));
        if (!tag) return ParseError::bad_tag;
        out.emplace_back(*tag, field.substr(eq + 1));
    }
    return out;
}

int main() {
    assert(to_int("42") == 42 && to_int("-7") == -7);
    assert(!to_int(" 42") && !to_int("+42") && !to_int("42x") && !to_int(""));

    std::string msg = "8=FIX.4.4|35=D|55=AAPL|";
    auto r = parse(msg);
    if (auto* fields = std::get_if<Fields>(&r)) {
        for (const auto& [tag, value] : *fields) std::cout << tag << ':' << value << ' ';   // structured binding
    }
    std::cout << '\n';
    assert(std::get<ParseError>(parse("8=FIX|x=1|")) == ParseError::bad_tag);
    assert(std::get<ParseError>(parse("8=FIX")) == ParseError::syntax);

    std::optional<std::string> nick;             // "a string or nothing"
    assert(nick.value_or("anonymous") == "anonymous");
    nick = "ada";
    assert(nick.has_value() && *nick == "ada");
}
```

The program prints `8:FIX.4.4 35:D 55:AAPL`.

`std::string_view` is a pointer and a length. `substr`, `find` and `remove_prefix` on a view allocate nothing; the caller keeps the characters alive. The fields returned above point into `msg`, so they are valid only while `msg` is. A view isn't null-terminated, so don't pass `.data()` to a C function that expects a C string. Take `std::string_view` by value for read-only text parameters: it accepts a `std::string`, a literal or a slice.

`std::optional<T>` is "a T or nothing". It replaces sentinels like `-1` that collide with real values. `*opt` on an empty optional is undefined; `value()` throws; `value_or(x)` supplies a default.

`std::variant<Fields, ParseError>` is "exactly one of these": here a result or the reason it failed. `std::get_if` returns a pointer or null, `std::get` throws on the wrong alternative.

`std::from_chars` (in `<charconv>`) parses numbers with no locale, no allocation and no exceptions, and reports where it stopped, so check that it consumed the whole field. It doesn't skip whitespace or accept `+`; for signed types it accepts a leading `-`. `std::stoi` by contrast skips leading whitespace, ignores trailing garbage and throws.

## Return the first online reading
id: first_online
difficulty: easy
minutes: 12
concepts: C++17, optional, structured bindings

A health check returns pairs of status (1 for online, 0 for offline) and a signed latency offset from each replica. Return the offset of the first online replica, or `std::nullopt` if none is online. Practice a structured binding by const reference.

`[(0, 7), (1, 0), (1, 5)]` gives a present zero. The grader shows an empty optional as `null`.

### Hints
- Use a range loop with `const auto& [online, x]`.
- Return immediately on the first online packet.

### Starter
```cpp
#include <optional>
#include <utility>
#include <vector>

std::optional<int> solve(const std::vector<std::pair<int, int>>& xs) {
    return std::nullopt;
}
```

### Solution
```cpp
#include <optional>
#include <utility>
#include <vector>

std::optional<int> solve(const std::vector<std::pair<int, int>>& xs) {
    for (const auto& [online, x] : xs)
        if (online) return x;
    return std::nullopt;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    return next((x for online, x in xs if online), None)

def cases():
    return [{"xs": xs} for xs in [
        [], [[0, 99]], [[1, -1]], [[0, 7], [1, 0], [1, 5]],
        [[0, 0], [0, 20], [1, -20]], [[1, 4], [1, 7]],
    ]]

def build():
    return Problem(slug="first_online", title="Return the first online reading", difficulty="easy",
                   summary="C++17, optional, structured bindings", params=["xs"], reference=reference, functional_cases=cases)
```

```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto xs = gym::as<std::vector<std::pair<int, int>>>(args[0]);
        return gym::timed([&] { return solve(xs); });
    });
}
```

### Editorial
The flag determines eligibility. Returning an integer constructs an engaged optional automatically. Stop at the first match. Worst-case time is linear, with constant auxiliary space.

```cpp
#include <optional>
#include <utility>
#include <vector>

std::optional<int> solve(const std::vector<std::pair<int, int>>& xs) {
    for (const auto& [online, x] : xs)
        if (online) return x;
    return std::nullopt;
}
```

## Parse numbers with from_chars
id: cpp_from_chars
minutes: 6
summary: std::from_chars parses a number from a character range with no allocation, no locale and explicit errors.
concepts: from_chars, string_view, std::errc, parsing

```cpp
#include <cassert>
#include <charconv>
#include <iostream>
#include <string_view>
#include <system_error>

// the whole of s must be an int
bool parse_int(std::string_view s, int& out) {
    auto [ptr, ec] = std::from_chars(s.data(), s.data() + s.size(), out);
    return ec == std::errc() && ptr == s.data() + s.size();
}

int main() {
    int v = 0;
    assert(parse_int("-42", v) && v == -42);
    assert(!parse_int("", v));                      // no digits: invalid_argument
    assert(!parse_int("+7", v));                    // no '+' and no leading spaces
    assert(!parse_int("12ms", v));                  // stopped early: ptr points at 'm'
    assert(!parse_int("99999999999", v));           // result_out_of_range

    std::string_view line = "cpu=93";
    auto eq = line.find('=');
    std::string_view value = line.substr(eq + 1);   // a view: no copy
    int cpu = 0;
    auto [end, ec] = std::from_chars(value.data(), value.data() + value.size(), cpu);
    assert(ec == std::errc() && end == line.data() + line.size());

    long long total = 0;
    std::string_view rest = "5 17 20";
    while (!rest.empty()) {
        long long x = 0;
        auto [p, e] = std::from_chars(rest.data(), rest.data() + rest.size(), x);
        if (e != std::errc()) break;
        total += x;
        rest.remove_prefix(p - rest.data());        // drop what was parsed
        if (!rest.empty()) rest.remove_prefix(1);   // and the separator
    }
    std::cout << cpu << ' ' << total << '\n';
}
```

The program prints `93 42`.

`std::from_chars(first, last, value)` (`<charconv>`) reads a number from the characters in `[first, last)`. It allocates nothing, ignores the locale, doesn't throw and accepts no leading whitespace and no `+`, only an optional `-` for signed types. It returns `{ptr, ec}`: `ptr` points just past the last character used, and `ec` is `std::errc()` on success, `std::errc::invalid_argument` when there are no digits or `std::errc::result_out_of_range` when the value doesn't fit. On failure `value` is left unchanged.

`from_chars` stops at the first character that isn't part of the number and still reports success. To require the whole field, also check `ptr == last`.

It pairs with `std::string_view`. `substr` and `remove_prefix` move a view's start without copying, and `data()` gives the pointer to pass. A view isn't null-terminated, which is why the C functions (`atoi`, `strtol`) can't be used on it safely, and `from_chars` can.

## Parse a list of integers without copies
id: parse_ints
difficulty: medium
minutes: 18
concepts: string_view, from_chars, optional

A metrics endpoint sends comma-separated integers such as `"12,-4,7"`. Parse them with `std::string_view` and `std::from_chars`, without allocating a string per field. Return `std::nullopt` if any field is empty, has anything but an optional `-` and digits, or doesn't fit in `long long`. An empty input is an empty list.

`"12,-4,7"` gives `[12, -4, 7]`. `"1,,2"`, `"1,+2"`, `"1, 2"` and `"9223372036854775808"` give `null`.

### Hints
- Loop: `auto comma = rest.find(',')`, take `rest.substr(0, comma)`, then `rest.remove_prefix(comma + 1)` until `comma == npos`.
- Success needs both `ec == std::errc{}` and `ptr == field.data() + field.size()`. Overflow sets `ec` to `errc::result_out_of_range`.
- `from_chars` rejects `+` and spaces by itself.

### Starter
```cpp
#include <optional>
#include <string_view>
#include <vector>

std::optional<std::vector<long long>> solve(std::string_view text) {
    return std::nullopt;
}
```

### Solution
```cpp
#include <charconv>
#include <optional>
#include <string_view>
#include <system_error>
#include <vector>

std::optional<std::vector<long long>> solve(std::string_view text) {
    std::vector<long long> out;
    if (text.empty()) return out;
    while (true) {
        auto comma = text.find(',');
        std::string_view field = text.substr(0, comma);
        long long value = 0;
        auto [ptr, ec] = std::from_chars(field.data(), field.data() + field.size(), value);
        if (field.empty() || ec != std::errc{} || ptr != field.data() + field.size()) return std::nullopt;
        out.push_back(value);
        if (comma == std::string_view::npos) return out;
        text.remove_prefix(comma + 1);
    }
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

import re


def reference(text):
    if text == "":
        return []
    out = []
    for f in text.split(","):
        if not re.fullmatch(r"-?[0-9]+", f) or not -2**63 <= int(f) < 2**63:
            return None
        out.append(int(f))
    return out

CASES = [
        ["12,-4,7"],
        [""],
        ["1,,2"],
        ["1,+2"],
        ["1, 2"],
        ["9223372036854775808"],
        ["-9223372036854775808"],
        ["5,"],
        [","],
        ["-"],
        ["007"],
        ["1e3"],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['text'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='parse_ints', title='Parse a list of integers without copies', difficulty='medium',
                   summary='string_view, from_chars, optional', params=['text'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        return gym::timed([&] { return solve(std::string_view(text)); });
    });
}
```

### Editorial
`find`, `substr` and `remove_prefix` on a `string_view` only move a pointer and a length. `from_chars` parses in place without locale or exceptions, and reports where it stopped: checking only `ec` would accept `"12abc"` as 12. Leading zeros are accepted, as `from_chars` does.

## When a view outlives its string
id: cpp_view_lifetimes
minutes: 6
summary: string_view and span don't own anything. Which expressions leave them dangling, and when to return a string instead.
concepts: string_view, span, lifetimes, temporaries, ownership

```cpp
#include <cassert>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

// Safe: the result points into the argument, which the caller owns.
std::string_view first_word(std::string_view text) { return text.substr(0, text.find(' ')); }

// Also safe: the text is new, so the function returns an owner.
std::string shout(std::string_view text) {
    std::string out(text);
    for (char& c : out) c = (c >= 'a' && c <= 'z') ? static_cast<char>(c - 'a' + 'A') : c;
    return out;
}

int main() {
    std::string line = "fetch logs now";
    std::string_view verb = first_word(line);        // points into `line`, which is still alive
    assert(verb.data() == line.data() && verb.size() == 5);

    // std::string_view bad = shout(line);           // the string dies at the semicolon
    // std::string_view bad = first_word(line + "!");   // so does this one: a view of a temporary
    std::string loud = shout(verb);                  // keep the owner, then make views of it

    std::vector<std::string> kept{std::string(verb)};   // storing for later: copy the characters
    line = "changed";                                // `verb` may now show other text or freed memory
    std::cout << loud << ' ' << kept[0] << '\n';
}
```

The program prints `FETCH fetch`.

A `std::string_view` is a pointer and a length; `std::span` is the same for any element type. Neither keeps the characters alive. Ask one question of every view: **who owns the characters, and does the owner live longer?**

- **Parameters** are the safe use. The caller's string outlives the call.
- **Return values** are safe only when they point into something the caller passed in or a string literal. Text the function *made* (lowercased, joined, formatted) has no owner once the function returns: return a `std::string`.
- **Members, containers and lambdas** outlive the expression that filled them. Store `std::string`, unless the class documents that the source must outlive it.

Short strings make these bugs hard to see. A `std::string` of up to 15 characters (in libstdc++) keeps them inside the object, on the stack, so a dangling view often still shows the right text until the stack is reused. Longer strings are on the heap, where AddressSanitizer reports `heap-use-after-free`. Test with strings longer than 15 characters.

## Fix the bug: header names that change
id: fix_header_names
difficulty: easy
minutes: 10
concepts: debugging, string_view, dangling, ownership

HTTP header names don't depend on case, so a proxy lowercases them. `header_names(raw)` takes a block of header lines separated by `\n` and returns the lowercased name of each line that has a `:`, in order. Names contain ASCII characters only.

`"Host: a.example\nContent-Type: text/html"` gives `{"host", "content-type"}`.

The proxy sometimes logs garbage instead of names, mostly for the long ones. Fix it. You may change the function's return type; the grader accepts any vector of something that converts to `std::string`.

### Hints
- What owns the characters of `name` when the function returns?
- The lowercased text exists nowhere in `raw`, so no view of `raw` can represent it.

### Starter
```cpp
#include <cctype>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

std::vector<std::string_view> header_names(const std::string& raw) {
    std::vector<std::string_view> names;
    std::istringstream in(raw);
    for (std::string line; std::getline(in, line);) {
        std::size_t colon = line.find(':');
        if (colon == std::string::npos) continue;
        std::string name = line.substr(0, colon);
        for (char& c : name) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        names.push_back(name);
    }
    return names;
}
```

### Solution
```cpp
#include <cctype>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

std::vector<std::string> header_names(const std::string& raw) {
    std::vector<std::string> names;
    std::istringstream in(raw);
    for (std::string line; std::getline(in, line);) {
        std::size_t colon = line.find(':');
        if (colon == std::string::npos) continue;
        std::string name = line.substr(0, colon);
        for (char& c : name) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        names.push_back(std::move(name));        // the vector owns the text
    }
    return names;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(raw):
    return [line.split(":", 1)[0].lower() for line in raw.split("\n") if ":" in line]


CASES = [
    "Strict-Transport-Security: max-age=1\nHost: a.example\nContent-Type: text/html",
    "Host: a",
    "",
    "no colon here\nX: 1\n: empty name\n",
    "\n".join(f"X-Internal-Trace-Header-{i}: v:{i}" for i in range(300)),
]


def cases():
    return [{"raw": c} for c in CASES]


def build():
    return Problem(slug="fix_header_names", title="Fix the bug: header names that change", difficulty="easy",
                   summary="debugging, string_view, dangling, ownership", params=["raw"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto raw = gym::as<std::string>(args[0]);
        return gym::timed([&] {
            auto names = header_names(raw);
            std::vector<std::string> out;
            for (const auto& name : names) out.emplace_back(name);
            return out;
        });
    });
}
```

### Editorial
`name` is a local string that is destroyed at the end of every loop turn, and the vector keeps a pointer to where its characters were. Short names live inside `name` itself, on the stack, so they may still look right or show the next line's name; long ones are read from freed heap memory.

Views of `raw` would be fine if the names were returned as written, since the caller owns `raw`. Lowercasing makes new text, and new text needs an owner: return `std::string`s and move each one into the vector. If allocations mattered, you could return views in the original case and compare them case-insensitively, which moves the work to the comparison.

## Trace one FIX field
id: field_trace
minutes: 5
summary: View boundaries for one tag=value field, and the full check on from_chars.
concepts: string_view, from_chars, parsing

Parse the first field of `35=D|49=DESK7|`. Offsets are byte positions from `base`, the start of the message:

```cpp
std::string_view msg = "35=D|49=DESK7|";
const char* base = msg.data();             // save it: remove_prefix moves msg.data()

auto bar = msg.find('|');                  // 4  (offset 3 is 'D')
auto field = msg.substr(0, bar);           // "35=D", offsets 0..3
auto eq = field.find('=');                 // 2
auto tag = field.substr(0, eq);            // "35", offsets 0..1
auto value = field.substr(eq + 1);         // "D", offset 3: value.data() == base + 3

int n = 0;
auto [ptr, ec] = std::from_chars(tag.data(), tag.data() + tag.size(), n);
bool ok = ec == std::errc{} && ptr == tag.data() + tag.size();   // true, n == 35

msg.remove_prefix(bar + 1);                // drops 5 bytes: msg == "49=DESK7|", msg.data() == base + 5
```

`value` still points at `base + 3` after the advance: it is a view into the message, not a copy, and nothing above allocates. Compare it with the saved `base`, because `msg.data()` has moved.

**The failure cases.** Both halves of the success check matter:

- Tag `"35x"` (from `35x=D|`): `from_chars` reads `35` and stops at `x`. `ec == std::errc{}` and `n == 35`, but `ptr == tag.data() + 2`, one short of the end. Only the pointer check rejects it.
- Empty tag (from `=D|`): nothing to read, so `ptr` stays at the start, which is also the end. `ptr == end` is true; `ec == std::errc::invalid_argument` rejects it.

## Parse and verify a FIX message
id: fix_fields
difficulty: hard
minutes: 40
concepts: C++17, string_view, variant, from_chars, parsing

FIX is the wire format between trading firms. A message is a sequence of `tag=value` fields, each terminated by SOH, shown here as `|`:

```text
8=FIX.4.4|9=62|35=D|49=DESK7|56=XNAS|11=ord-42|55=AAPL|54=1|38=100|44=189.25|10=209|
```

Implement `parse_fix(std::string_view msg)`. Return all fields in order, with values as views into `msg`, or the first error found in this order:

1. `syntax`: the message is empty or doesn't end with `|`; a field has no `=`; a tag isn't 1 to 5 ASCII digits without a leading zero; a value is empty.
2. `duplicate`: a tag appears twice.
3. `header`: fewer than three fields, or the first tag isn't 8, or the second isn't 9.
4. `checksum`: the last tag isn't 10.
5. `length`: tag 9's value isn't a decimal number without leading zeros equal to the **body length**, the number of bytes from the start of the third field up to and including the `|` before `10=`.
6. `checksum`: tag 10's value isn't exactly three digits equal to the sum of all bytes before `10=`, modulo 256.

Values may contain `=` (split at the first one). Bytes are bytes: values can hold UTF-8, and lengths count bytes.

### Hints
- Walk the message with `find('|', pos)` and record where each field starts. The starts give you both the body length and the checksum range.
- `from_chars` into an `int` accepts `-5`. Check the first character is `1` to `9` before calling it.
- Sum bytes as `unsigned char`, or a UTF-8 byte above 127 becomes negative.

### Starter
```cpp
#include <charconv>
#include <string_view>
#include <utility>
#include <variant>
#include <vector>

enum class ParseError { syntax, duplicate, header, length, checksum };
using Fields = std::vector<std::pair<int, std::string_view>>;

std::variant<Fields, ParseError> parse_fix(std::string_view msg) {
    return ParseError::syntax;
}
```

### Solution
```cpp
#include <charconv>
#include <cstddef>
#include <string_view>
#include <unordered_set>
#include <utility>
#include <variant>
#include <vector>

enum class ParseError { syntax, duplicate, header, length, checksum };
using Fields = std::vector<std::pair<int, std::string_view>>;

static bool whole_number(std::string_view s, std::size_t& value) {
    if (s.empty() || (s.size() > 1 && s[0] == '0')) return false;
    auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), value);
    return ec == std::errc() && end == s.data() + s.size();
}

std::variant<Fields, ParseError> parse_fix(std::string_view msg) {
    if (msg.empty() || msg.back() != '|') return ParseError::syntax;
    Fields fields;
    std::vector<std::size_t> starts;
    for (std::size_t pos = 0; pos < msg.size();) {
        std::size_t end = msg.find('|', pos);
        std::string_view field = msg.substr(pos, end - pos);
        std::size_t eq = field.find('=');
        if (eq == std::string_view::npos || eq == 0 || eq > 5 || eq + 1 == field.size()) return ParseError::syntax;
        if (field[0] < '1' || field[0] > '9') return ParseError::syntax;
        int tag = 0;
        auto [stop, ec] = std::from_chars(field.data(), field.data() + eq, tag);
        if (ec != std::errc() || stop != field.data() + eq) return ParseError::syntax;
        fields.emplace_back(tag, field.substr(eq + 1));
        starts.push_back(pos);
        pos = end + 1;
    }
    std::unordered_set<int> seen;
    for (const auto& [tag, value] : fields)
        if (!seen.insert(tag).second) return ParseError::duplicate;
    if (fields.size() < 3 || fields[0].first != 8 || fields[1].first != 9) return ParseError::header;
    if (fields.back().first != 10) return ParseError::checksum;
    std::size_t body = 0;
    if (!whole_number(fields[1].second, body) || body != starts.back() - starts[2]) return ParseError::length;
    std::string_view sum_text = fields.back().second;
    std::size_t claimed = 0;
    if (sum_text.size() != 3 || sum_text[0] < '0' || sum_text[0] > '9') return ParseError::checksum;
    auto [stop, ec] = std::from_chars(sum_text.data(), sum_text.data() + 3, claimed);
    if (ec != std::errc() || stop != sum_text.data() + 3) return ParseError::checksum;
    unsigned sum = 0;
    for (std::size_t i = 0; i < starts.back(); ++i) sum += static_cast<unsigned char>(msg[i]);
    if (sum % 256 != claimed) return ParseError::checksum;
    return fields;
}
```

### Files
```python file=problem.py
import random
import re

from gymkit.spec import Problem


def frame(body_fields, length=None, checksum=None, head=("8", "FIX.4.4")):
    body = "".join(f"{t}={v}|" for t, v in body_fields)
    n = len(body.encode())
    msg = f"{head[0]}={head[1]}|9={n if length is None else length}|" + body
    cs = sum(msg.encode()) % 256 if checksum is None else checksum
    return msg + (f"10={cs:03d}|" if isinstance(cs, int) else f"10={cs}|")


def reference(msg):
    result = check(msg)
    return result if len(result) == 2 else [result[0], []]


def check(msg):
    raw = msg.encode()
    s = raw.decode("latin-1")
    if not s or not s.endswith("|"):
        return ["syntax"]
    fields, starts, pos = [], [], 0
    for part in s[:-1].split("|"):
        tag, eq, value = part.partition("=")
        if not eq or not value or not re.fullmatch(r"[1-9][0-9]{0,4}", tag):
            return ["syntax"]
        fields.append((int(tag), value))
        starts.append(pos)
        pos += len(part) + 1
    tags = [t for t, _ in fields]
    if len(set(tags)) != len(tags):
        return ["duplicate"]
    if len(fields) < 3 or tags[0] != 8 or tags[1] != 9:
        return ["header"]
    if tags[-1] != 10:
        return ["checksum"]
    length = fields[1][1]
    if not re.fullmatch(r"0|[1-9][0-9]*", length) or int(length) != starts[-1] - starts[2]:
        return ["length"]
    cs = fields[-1][1]
    if not re.fullmatch(r"[0-9]{3}", cs) or int(cs) != sum(raw[:starts[-1]]) % 256:
        return ["checksum"]
    return ["ok", [[t, v.encode("latin-1").decode()] for t, v in fields]]


ORDER = [(35, "D"), (49, "DESK7"), (56, "XNAS"), (11, "ord-42"), (55, "AAPL"), (54, "1"), (38, "100"), (44, "189.25")]


def small_checksum(digits):
    """A message whose checksum is below 100, written with `digits` digits instead of three."""
    for n in range(1, 300):
        msg = frame([(35, "D"), (58, "x" * n)])
        value = int(msg[-4:-1])
        if 10 <= value < 100:
            return msg[:-4] + f"{value:0{digits}d}|"


def mutate(rng, msg):
    i = rng.randrange(len(msg))
    choice = rng.randrange(4)
    if choice == 0:
        return msg[:i] + msg[i + 1:]
    if choice == 1:
        return msg[:i] + rng.choice("|=0123456789AZ-") + msg[i:]
    if choice == 2:
        return msg[:i] + rng.choice("|=0123456789AZ") + msg[i + 1:]
    return msg[:i] + msg[i:].replace("|", "", 1)


def cases():
    good = frame(ORDER)
    msgs = [
        good,
        frame([(35, "0")]),
        frame([(35, "D"), (58, "a=b=c")]),
        frame([(35, "D"), (58, "prix 12,50 €")]),
        frame([(35, "D"), (99999, "x")]),
        "", "8=FIX.4.4", "8=FIX.4.4|9=5|35=D|10=000",
        frame([(35, "D"), (100000, "x")]),
        frame([(35, "D"), (7, "")]),
        frame([(35, "D"), (55, "A")]).replace("55=", "055="),
        frame([(35, "D"), (55, "A")]).replace("55=", "-5="),
        frame([(35, "D"), (55, "A")]).replace("55=", "+5="),
        frame([(35, "D"), (55, "A")]).replace("55=A", "55A"),
        frame([(35, "D"), (55, "A"), (55, "B")]),
        frame([(35, "D"), (8, "x")]),
        "9=5|8=FIX.4.4|35=D|10=000|",
        "8=FIX.4.4|9=0|10=000|",
        "8=FIX.4.4|9=5|35=D|",
        good[: good.index("10=")] + "58=late|" + good[good.index("10="):],
        frame([(35, "D")], length=5),
        frame([(35, "D")], length="05"),
        frame([(35, "D")], length="+5"),
        frame([(35, "D")], length="99999999999999999999999"),
        frame([(35, "D")], checksum=0) if sum(frame([(35, "D")]).encode()) % 256 else frame([(35, "D")], checksum=1),
        small_checksum(2),
        small_checksum(3),
        small_checksum(4),
        frame([(35, "D")], checksum="12"),
        frame([(35, "D")], checksum="1234"),
        frame([(35, "D")], checksum="-12"),
        frame([(35, "D")], checksum=" 12"),
        good + "x",
        good + "|",
    ]
    rng = random.Random(4)
    for _ in range(120):
        msgs.append(mutate(rng, frame(rng.sample(ORDER, rng.randrange(1, len(ORDER))))))
    return [{"msg": m} for m in msgs]


def build():
    return Problem(slug="fix_fields", title="Parse and verify a FIX message", difficulty="hard",
                   summary="C++17, string_view, variant, from_chars, parsing", params=["msg"], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto msg = gym::as<std::string>(args[0]);
        return gym::timed([&] {
            auto result = parse_fix(msg);
            std::vector<std::pair<int, std::string>> fields;
            std::string status = "ok";
            if (auto* f = std::get_if<Fields>(&result)) {
                for (const auto& [tag, value] : *f) {
                    // A view must point into msg, not into a copy.
                    if (value.data() < msg.data() || value.data() + value.size() > msg.data() + msg.size())
                        throw std::runtime_error("field " + std::to_string(tag) + " does not view the input");
                    fields.emplace_back(tag, std::string(value));
                }
            } else {
                const char* names[] = {"syntax", "duplicate", "header", "length", "checksum"};
                status = names[static_cast<int>(std::get<ParseError>(result))];
            }
            return std::make_pair(status, fields);
        });
    });
}
```

### Editorial
The parse is one forward scan. Recording each field's start offset as you go makes the two integrity checks arithmetic: the body runs from `starts[2]` to `starts.back()`, and the checksum covers `[0, starts.back())`. Values are `substr` views of the input, and the grader checks that they point into it.

Traps the tests target:

- `from_chars` for a signed type accepts `-5`, so `-5=x` passes unless you check the first character. It rejects `+5` and leading spaces.
- `char` is signed on x86, so summing `msg[i]` subtracts for UTF-8 bytes. Cast to `unsigned char`.
- The body length counts bytes. A value like `12,50 €` is 9 bytes, not 7 characters.
- `std::stoi` would accept `" 12"` and `"12abc"` as a checksum and throws on overflow; `from_chars` with an end-pointer check rejects both and reports overflow in `ec`.
- Order of errors matters: a duplicate tag 10 is `duplicate`, not `checksum`.

Linear time. The only allocations are the result vector and the duplicate set.

```cpp
#include <charconv>
#include <cstddef>
#include <string_view>
#include <unordered_set>
#include <utility>
#include <variant>
#include <vector>

enum class ParseError { syntax, duplicate, header, length, checksum };
using Fields = std::vector<std::pair<int, std::string_view>>;

static bool whole_number(std::string_view s, std::size_t& value) {
    if (s.empty() || (s.size() > 1 && s[0] == '0')) return false;
    auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), value);
    return ec == std::errc() && end == s.data() + s.size();
}

std::variant<Fields, ParseError> parse_fix(std::string_view msg) {
    if (msg.empty() || msg.back() != '|') return ParseError::syntax;
    Fields fields;
    std::vector<std::size_t> starts;
    for (std::size_t pos = 0; pos < msg.size();) {
        std::size_t end = msg.find('|', pos);
        std::string_view field = msg.substr(pos, end - pos);
        std::size_t eq = field.find('=');
        if (eq == std::string_view::npos || eq == 0 || eq > 5 || eq + 1 == field.size()) return ParseError::syntax;
        if (field[0] < '1' || field[0] > '9') return ParseError::syntax;
        int tag = 0;
        auto [stop, ec] = std::from_chars(field.data(), field.data() + eq, tag);
        if (ec != std::errc() || stop != field.data() + eq) return ParseError::syntax;
        fields.emplace_back(tag, field.substr(eq + 1));
        starts.push_back(pos);
        pos = end + 1;
    }
    std::unordered_set<int> seen;
    for (const auto& [tag, value] : fields)
        if (!seen.insert(tag).second) return ParseError::duplicate;
    if (fields.size() < 3 || fields[0].first != 8 || fields[1].first != 9) return ParseError::header;
    if (fields.back().first != 10) return ParseError::checksum;
    std::size_t body = 0;
    if (!whole_number(fields[1].second, body) || body != starts.back() - starts[2]) return ParseError::length;
    std::string_view sum_text = fields.back().second;
    std::size_t claimed = 0;
    if (sum_text.size() != 3 || sum_text[0] < '0' || sum_text[0] > '9') return ParseError::checksum;
    auto [stop, ec] = std::from_chars(sum_text.data(), sum_text.data() + 3, claimed);
    if (ec != std::errc() || stop != sum_text.data() + 3) return ParseError::checksum;
    unsigned sum = 0;
    for (std::size_t i = 0; i < starts.back(); ++i) sum += static_cast<unsigned char>(msg[i]);
    if (sum % 256 != claimed) return ParseError::checksum;
    return fields;
}
```

# 14 · Templates, concepts, ranges and iterators
Write one function or class for many types, compose lazy pipelines and make your own ranges.

## Function and class templates
id: cpp_templates
minutes: 10
summary: Write a function or class once for many types; deduction, non-type parameters, if constexpr and where templates live.
concepts: function templates, class templates, template argument deduction, non-type template parameters, if constexpr, type traits

```cpp
#include <array>
#include <cassert>
#include <cstddef>
#include <iostream>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

template <class T>
T largest(const std::vector<T>& v) {              // T is deduced from the argument
    T best = v.at(0);
    for (const T& x : v) if (best < x) best = x;   // requires only operator<
    return best;
}

template <class T, std::size_t N>                  // a type and a compile-time value
class RingLog {
public:
    void push(T value) {
        items_[next_ % N] = std::move(value);
        ++next_;
    }
    std::size_t size() const { return next_ < N ? next_ : N; }
    const T& newest() const { return items_[(next_ - 1) % N]; }
private:
    std::array<T, N> items_{};
    std::size_t next_ = 0;
};

template <class T>
std::string show(const T& x) {
    if constexpr (std::is_arithmetic_v<T>) return std::to_string(x);   // only the taken branch is compiled
    else return "\"" + std::string(x) + "\"";
}

template <class T>
constexpr T square(T x) { return x * x; }

int main() {
    assert(largest(std::vector<int>{3, 9, 2}) == 9);
    assert(largest(std::vector<std::string>{"pear", "apple"}) == "pear");
    assert(largest<double>({1.5, 0.5}) == 1.5);     // explicit argument: a braced list can't be deduced

    RingLog<std::string, 2> log;                    // one class per (type, size) combination
    log.push("a"); log.push("b"); log.push("c");
    assert(log.size() == 2 && log.newest() == "c");

    assert(show(42) == "42" && show("id") == "\"id\"");
    static_assert(square(12) == 144);               // evaluated at compile time
    std::vector v{1, 2, 3};                         // class template argument deduction: vector<int>
    std::cout << show(v.size()) << ' ' << show(square(1.5)) << '\n';
}
```

The program prints `3 2.250000`.

A **template** is a pattern the compiler stamps out for each set of arguments it is used with: `largest<int>` and `largest<std::string>` are two separate functions, each as fast as a hand-written one. The compiler deduces template arguments from function arguments; write them explicitly (`largest<double>(...)`) when it can't.

Templates are checked when instantiated. `largest` works for any `T` with `<`; call it with a type without `<` and the error points inside the template, often pages deep. C++20 **concepts** (later in this chapter) state the requirement up front.

**Non-type parameters** (`std::size_t N`) put values into the type, as `std::array<int, 4>` does: the size costs no memory and is known to the optimizer. **`if constexpr`** discards the branch not taken, so it may contain code that wouldn't compile for this `T`. `<type_traits>` (`std::is_arithmetic_v`, `std::is_same_v`, `std::decay_t`) asks questions about types at compile time.

Template definitions go in **headers**: the compiler needs the full body in every file that instantiates it. Templates trade compile time and binary size for speed and type safety; keep the template part small and put type-independent code in ordinary functions.

## Write a generic running summary
id: summary_stats
difficulty: medium
minutes: 18
concepts: class templates, type traits, if constexpr, std::optional

Dashboards keep running summaries of different metrics: request counts (`long long`), latencies (`double`) and status labels (`std::string`). Write `template <class T> class Summary`:

- `void add(const T& x)`
- `long long count() const`
- `const T& min() const` and `const T& max() const`: smallest and largest by `<`; the **first** one seen wins ties. Only called after at least one `add`.
- `double mean() const`, **only** for arithmetic `T`: the average as a `double`, 0 when empty. For `long long` values the sum can exceed 2⁶³, so don't keep it in `T`.

The grader instantiates `Summary<long long>`, `Summary<double>` and `Summary<std::string>`; the `std::string` version must compile without `mean`.

### Hints
- `std::optional<T> min_, max_;` handles "nothing yet". Replace only when `x < *min_` (strict), so ties keep the first.
- Accumulate the sum in a `long double` or a `double` member; a member function of a class template is only compiled if it is called, or constrain it with `requires std::is_arithmetic_v<T>`.

### Starter
```cpp
template <class T>
class Summary {
public:
    void add(const T& x) {}
};
```

### Solution
```cpp
#include <optional>
#include <type_traits>

template <class T>
class Summary {
public:
    void add(const T& x) {
        ++count_;
        if (!min_ || x < *min_) min_ = x;
        if (!max_ || *max_ < x) max_ = x;
        if constexpr (std::is_arithmetic_v<T>) sum_ += static_cast<long double>(x);
    }
    long long count() const { return count_; }
    const T& min() const { return *min_; }
    const T& max() const { return *max_; }
    double mean() const requires std::is_arithmetic_v<T> {
        return count_ == 0 ? 0.0 : static_cast<double>(sum_ / count_);
    }

private:
    long long count_ = 0;
    std::optional<T> min_, max_;
    long double sum_ = 0;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def first_extreme(xs, better):
    best = None
    for x in xs:
        if best is None or better(x, best):
            best = x
    return best


def reference(ints, floats, labels):
    out = []
    for xs, arith in [(ints, True), (floats, True), (labels, False)]:
        row = [len(xs)]
        if xs:
            row += [first_extreme(xs, lambda a, b: a < b), first_extreme(xs, lambda a, b: b < a)]
        if arith:
            row.append(sum(xs) / len(xs) if xs else 0.0)
        out.append(row)
    return out


def extra():
    rng = random.Random(12)
    return [{"ints": [rng.randrange(-10**12, 10**12) for _ in range(50)],
             "floats": [rng.uniform(-5, 5) for _ in range(50)],
             "labels": [rng.choice(["ok", "slow", "error", "Ok", ""]) for _ in range(20)]} for _ in range(3)]

CASES = [
        [[3, 9, 2], [0.5, 1.5], ["ok", "error", "slow"]],
        [[], [], []],
        [[9223372036854775807, 9223372036854775807, 9223372036854775807], [-0.0, 0.0], ["b", "a", "a"]],
        [[-9223372036854775807, -1], [1e300, 1e300], [""]],
]


def cases():
    return [dict(zip(['ints', 'floats', 'labels'], c)) for c in CASES] + extra()


def build():
    return Problem(slug='summary_stats', title='Write a generic running summary', difficulty='medium',
                   summary='class templates, type traits, if constexpr, std::optional',
                   params=['ints', 'floats', 'labels'], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

template <class T>
gym::Raw row(const std::vector<T>& xs) {
    Summary<T> s;
    for (const T& x : xs) s.add(x);
    std::string out = "[" + gym::dump(s.count());
    if (s.count() > 0) out += "," + gym::dump(s.min()) + "," + gym::dump(s.max());
    if constexpr (std::is_arithmetic_v<T>) out += "," + gym::dump(s.mean());
    return gym::Raw{out + "]"};
}

int main() {
    return gym::serve([](const gym::Json& args) {
        auto ints = gym::as<std::vector<long long>>(args[0]);
        auto floats = gym::as<std::vector<double>>(args[1]);
        auto labels = gym::as<std::vector<std::string>>(args[2]);
        return gym::timed([&] { return std::vector<gym::Raw>{row(ints), row(floats), row(labels)}; });
    });
}
```

### Editorial
One template serves three metric types, and `if constexpr` plus a `requires` clause keep the arithmetic parts out of `Summary<std::string>`: without them, `sum_ += x` would fail to compile for strings. Keeping the sum in `long double` (or `double`) avoids the overflow of three `LLONG_MAX` values, at the cost of exactness for huge sums. `std::optional<T>` expresses "no minimum yet" without inventing a sentinel like `INT_MAX`, which doesn't exist for strings. The strict `<` comparisons keep the first of equal values, which matters for `-0.0` and `0.0`: they compare equal, but print differently.

## Ask questions about a type
id: cpp_type_traits
minutes: 9
summary: Choose code per type with if constexpr, type traits and small concepts, and give several classes shared behavior with CRTP.
concepts: type traits, concepts, requires expression, if constexpr, CRTP, static polymorphism

```cpp
#include <iostream>
#include <string>
#include <type_traits>
#include <vector>

template <class T>
concept Sized = requires(const T& x) { x.size(); };  // true when x.size() compiles

template <class T>
std::string describe(const T& x) {
    if constexpr (std::is_same_v<T, bool>) return x ? "yes" : "no";   // before is_integral: bool is integral too
    else if constexpr (std::is_integral_v<T>) return "int " + std::to_string(x);
    else if constexpr (Sized<T>) return "size " + std::to_string(x.size());
    else static_assert(!sizeof(T), "describe: unsupported type");     // only fails if this branch is compiled
}

// CRTP: the base is a template that receives the derived class, so it can call it without virtual.
template <class Derived>
struct Printable {
    std::string line() const { return "[" + static_cast<const Derived&>(*this).text() + "]"; }
};
struct Host : Printable<Host> {
    std::string name = "db-1";
    std::string text() const { return name; }
};

int main() {
    static_assert(Sized<std::vector<int>> && !Sized<double>);
    static_assert(std::is_same_v<std::remove_cvref_t<const int&>, int>);
    std::cout << describe(true) << ", " << describe(7L) << ", " << describe(std::vector{1, 2}) << ' '
              << Host{}.line() << '\n';
}
```

The program prints `yes, int 7, size 2 [db-1]`.

**Type traits** (`<type_traits>`) are questions about types, answered by the compiler: `is_same_v`, `is_integral_v`, `is_arithmetic_v`. Others compute a type: `remove_cvref_t<const T&>` is `T`, and `std::ranges::range_value_t<R>` is the element type of a range.

**A concept with a `requires` expression** asks whether some code would compile. `Sized` is true for every type with a `size()` member, including ones you haven't heard of. Before C++20 this took `std::void_t` and template specializations, which you will meet in older code.

`if constexpr` picks the branch while compiling, and in a template the branches not taken aren't compiled for that type. The **order** of the tests matters, from most specific to most general: `bool` and `char` are integral types, and `std::string` is also a range of `char`.

A plain `static_assert(false)` in the last branch is an error on older compilers even when the branch isn't used. Making the condition depend on `T`, as in `!sizeof(T)`, delays the check until someone calls the template with that type.

**CRTP** (the curiously recurring template pattern) gives several classes shared functions without a virtual call: `Printable<Host>` knows that it is part of a `Host` and casts itself. There is no common base type, so you can't keep a `Host` and a `Disk` in one vector this way; use a virtual interface or `std::variant` when you need that. C++23 can write the same base without a template parameter, as `std::string line(this const auto& self)`.

## Turn any value into JSON
id: to_json
difficulty: hard
minutes: 25
concepts: if constexpr, concepts, type traits, recursion on types, ranges

A telemetry library sends values of many types as JSON. Write `template <class T> std::string to_json(const T& value)`. The format depends on the type, chosen at compile time:

| `T` | Output |
|---|---|
| `bool` | `true` or `false` |
| other integers | the number |
| `std::string`, `std::string_view`, string literals | a string in double quotes, with `"` and `\` preceded by `\`, and a newline written as `\n` |
| `std::optional<U>` | `null`, or the value |
| a map (a range with a `mapped_type`) with string keys | `{"key":value,...}` in iteration order |
| any other range | `[value,...]` |
| a class with a `const` member function `to_json()` returning `std::string` | whatever that returns |

There are no spaces outside strings. Types nest in any way: a map of vectors of optionals works. A class with its own `to_json()` uses it even if it is also a range. Any other type (a `double`, for example) must fail to compile.

### Hints
- Test in this order: own `to_json()`, `bool`, integer, string, optional, map, range.
- `std::convertible_to<const T&, std::string_view>` is true for all the string types, including `char[6]`.
- `requires { typename T::mapped_type; }` detects maps. For `optional`, write a small trait: a template variable that is `false`, specialized to `true` for `std::optional<U>`.
- Loop over a range with `for (const auto& item : value)` and call `to_json(item)`. For a `std::vector<bool>`, `item` is a proxy, not a `bool`: name the element type with `std::ranges::range_value_t<T>`.

### Starter
```cpp
#include <string>

template <class T>
std::string to_json(const T& value) {
    return "";
}
```

### Solution
```cpp
#include <concepts>
#include <optional>
#include <ranges>
#include <string>
#include <string_view>
#include <type_traits>

template <class T>
concept HasToJson = requires(const T& x) { { x.to_json() } -> std::convertible_to<std::string>; };

template <class T>
concept MapLike = std::ranges::range<const T> && requires { typename T::mapped_type; };

template <class T> inline constexpr bool is_optional = false;
template <class T> inline constexpr bool is_optional<std::optional<T>> = true;

inline std::string json_string(std::string_view text) {
    std::string out = "\"";
    for (char c : text) {
        if (c == '\n') out += "\\n";
        else {
            if (c == '"' || c == '\\') out += '\\';
            out += c;
        }
    }
    return out + '"';
}

template <class T>
std::string to_json(const T& value) {
    if constexpr (HasToJson<T>) return value.to_json();
    else if constexpr (std::is_same_v<T, bool>) return value ? "true" : "false";
    else if constexpr (std::is_integral_v<T>) return std::to_string(value);
    else if constexpr (std::convertible_to<const T&, std::string_view>) return json_string(value);
    else if constexpr (is_optional<T>) return value ? to_json(*value) : "null";
    else if constexpr (MapLike<T>) {
        std::string out = "{";
        for (const auto& [key, item] : value) {
            if (out.size() > 1) out += ',';
            out += json_string(key) + ':' + to_json(item);
        }
        return out + '}';
    } else if constexpr (std::ranges::range<const T>) {
        std::string out = "[";
        for (const std::ranges::range_value_t<const T>& item : value) {   // names bool for vector<bool>'s proxies
            if (out.size() > 1) out += ',';
            out += to_json(item);
        }
        return out + ']';
    } else {
        static_assert(!sizeof(T), "to_json: unsupported type");
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

EXPECTED = {
    "bool": "[true,false]",
    "integers": "[0,-5,9223372036854775807,255]",
    "strings": r'["plain","say \"hi\"","C:\\tmp","two\nlines","literal","view",""]',
    "optional": "[null,7,null,\"x\"]",
    "vector": "[[1,2,3],[],[[1],[],[2,3]]]",
    "bits": "[true,false,true]",
    "map": '[{"a":1,"b":2},{},{"q\\"":[null,3]}]',
    "custom": '[{"id":7},[{"id":1},{"id":2}],{"x":{"id":3}}]',
    "custom range": '"3 items"',
    "array and set": '[[4,5],["a","b"],[1,2,3]]',
    "look-alike types": "[true,true,false,false]",
}


def reference(kind):
    return EXPECTED[kind]


def cases():
    return [{"kind": k} for k in EXPECTED]


def build():
    return Problem(slug="to_json", title="Turn any value into JSON", difficulty="hard",
                   summary="if constexpr, concepts, type traits, recursion on types, ranges", params=["kind"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <array>
#include <climits>
#include <cstdint>
#include <map>
#include <optional>
#include <set>
#include <span>
#include <string_view>
#include <unordered_map>
#include "gym_io.hpp"
#include "solution.cpp"

struct Id {
    int id;
    std::string to_json() const { return "{\"id\":" + std::to_string(id) + "}"; }
};
struct Bag : std::vector<int> {                      // a range with its own format
    using std::vector<int>::vector;
    std::string to_json() const { return "\"" + std::to_string(size()) + " items\""; }
};

int main() {
    return gym::serve([](const gym::Json& args) {
        auto kind = gym::as<std::string>(args[0]);
        return gym::timed([&]() -> std::string {
            std::string out = "[";
            auto put = [&](const auto& value) { out += (out.size() > 1 ? "," : "") + to_json(value); };
            if (kind == "bool") { put(true); put(false); }
            else if (kind == "integers") { put(0); put(-5); put(LLONG_MAX); put(std::uint8_t{255}); }
            else if (kind == "strings") {
                put(std::string("plain")); put(std::string("say \"hi\"")); put(std::string("C:\\tmp"));
                put(std::string("two\nlines")); put("literal"); put(std::string_view("view")); put(std::string());
            } else if (kind == "optional") {
                put(std::optional<int>{}); put(std::optional<int>{7});
                put(std::optional<std::string>{}); put(std::optional<std::string>{"x"});
            } else if (kind == "vector") {
                put(std::vector<int>{1, 2, 3}); put(std::vector<std::string>{});
                put(std::vector<std::vector<int>>{{1}, {}, {2, 3}});
            } else if (kind == "bits") return to_json(std::vector<bool>{true, false, true});
            else if (kind == "map") {
                put(std::map<std::string, int>{{"b", 2}, {"a", 1}}); put(std::unordered_map<std::string, bool>{});
                put(std::map<std::string, std::vector<std::optional<int>>>{{"q\"", {std::nullopt, 3}}});
            } else if (kind == "custom") {
                put(Id{7}); put(std::vector<Id>{{1}, {2}}); put(std::map<std::string, Id>{{"x", Id{3}}});
            } else if (kind == "custom range") return to_json(Bag{1, 2, 3});
            else if (kind == "array and set") {
                int raw[] = {1, 2, 3};
                put(std::array<int, 2>{4, 5}); put(std::set<std::string>{"b", "a"}); put(std::span<const int>(raw));
            } else {
                // A char is an integer here, and an optional empty string is not an empty optional.
                put(to_json('A') == "65"); put(to_json(std::optional<std::string>{""}) == "\"\"");
                put(to_json(false) == "0"); put(to_json(std::string("1")) == "1");
            }
            return out + "]";
        });
    });
}
```

### Editorial
The function is one chain of `if constexpr`, and most of the work is its order. `bool` is integral, so it comes before the integers. `std::string` is a range of `char`, so strings come before ranges, or `"ab"` becomes `[97,98]`. A map is a range of pairs, so it comes before the plain range. A type's own `to_json()` comes first of all, because the author of a type knows best.

Each test asks what the type **can do** instead of naming types: anything convertible to `string_view` is text, anything with a `mapped_type` that can be iterated is a map. So `std::unordered_map`, `std::set` and `std::span` work without being mentioned. `std::optional` is named explicitly, since "can be dereferenced and tested" would also match raw pointers.

`std::vector<bool>` returns proxy objects from its iterators. Deducing `T` from one gives a library-internal type that isn't `bool`. Binding it to `const std::ranges::range_value_t<const T>&` converts it to a real `bool`.

The recursion is on types: `to_json<map<string, vector<optional<int>>>>` instantiates `to_json` for the vector, the optional and the `int`, each compiled once and with no run-time dispatch. Concatenating strings copies nested parts repeatedly; a production serializer appends to one output buffer passed by reference.

## Constrain, borrow, compose
id: cpp20_concepts
minutes: 10
summary: Concepts and requires, std::span, and lazy range adapters.
concepts: C++20, concepts, requires, span, ranges, views

```cpp
#include <algorithm>
#include <cassert>
#include <concepts>
#include <iostream>
#include <ranges>
#include <span>
#include <vector>

template <class P>
concept PricePolicy = requires(const P& p, long long ticks) {    // what a policy must provide
    { p.accept(ticks) } -> std::same_as<bool>;
};

struct AtLeast {
    long long min;
    bool accept(long long t) const { return t >= min; }
};

long long count(std::span<const long long> prices, const PricePolicy auto& policy) {
    long long n = 0;
    for (long long p : prices) n += policy.accept(p);
    return n;
}

template <std::integral T>                       // a standard concept as a constraint
T midpoint_floor(T a, T b) { return a + (b - a) / 2; }

struct Fill { long long price; int qty; };

int main() {
    std::vector<long long> prices{100, 105, 99, 120};
    assert(count(prices, AtLeast{100}) == 3);    // vector -> span, no copy
    long long raw[] = {1, 2, 3};
    assert(count(raw, AtLeast{2}) == 2);         // a C array converts too
    // count(prices, 5);                         // error at this line: int does not satisfy PricePolicy
    static_assert(PricePolicy<AtLeast> && !PricePolicy<int>);
    assert(midpoint_floor(2, 9) == 5);

    std::vector<Fill> fills{{101, 500}, {102, 1500}, {99, 2000}, {103, 100}, {98, 1200}};
    auto big_prices = fills
        | std::views::filter([](const Fill& f) { return f.qty >= 1000; })
        | std::views::transform(&Fill::price)
        | std::views::take(2);                   // nothing has run yet
    std::vector<long long> got;
    for (long long p : big_prices) got.push_back(p);   // the filter runs here, and stops after two
    assert((got == std::vector<long long>{102, 99}));

    for (long long p : prices | std::views::reverse | std::views::take(2)) std::cout << p << ' ';
    auto squares = std::views::iota(1, 6) | std::views::transform([](int x) { return x * x; });
    std::cout << std::ranges::max(squares) << '\n';
    std::ranges::sort(prices);                   // range algorithms take the container
    assert(std::ranges::is_sorted(prices));
}
```

The program prints `120 99 25`.

A **concept** names what a template needs. The error appears at the call site, not 40 lines deep in the instantiation. A `requires` expression checks syntax (the expression compiles, with this result type), not meaning: `{ e } -> std::same_as<bool>` is exact, `std::convertible_to<bool>` would also accept an `int`. The standard library defines many (`std::integral`, `std::floating_point`, `std::invocable`, `std::ranges::forward_range`). `const PricePolicy auto&` is the short form of a constrained template parameter.

`std::span<const T>` is a pointer and a length over contiguous memory. A `std::vector`, `std::array` or C array converts to it. Like `string_view`, it doesn't own anything, and it dangles when the vector reallocates.

**Ranges** compose lazily. Nothing runs until you iterate; `take(2)` stops after two survivors, so the filter runs only as far as needed. Adapters hold references to `fills` and to anything the lambdas capture by reference. `views::filter` caches its first position, so iterate a filter view through a non-`const` reference, and don't reuse it after the underlying container changes. A view's `end()` is often a sentinel of a different type, so `std::vector<T>(v.begin(), v.end())` doesn't accept it; loop, or use C++23's `std::ranges::to<std::vector>()`. `std::ranges::sort(v)` and the other `std::ranges::` algorithms take a whole container and accept projections such as `&Fill::price`.

## Extract the first three alerts
id: alerts
difficulty: medium
minutes: 18
concepts: C++20, ranges, iterators

Keep readings strictly above 4. For the first three that qualify, report the excess over 4 in input order. Return as many as exist, including duplicates. Values are within ±1000.

`[3, 5, 4, 9, 5, 20]` gives `[1, 5, 1]`. Build a C++20 view and collect the results into a vector.

### Hints
- Filter before limiting the number of outputs.
- Collect into an owned vector so the result can outlive the input.

### Starter

```cpp
#include <ranges>
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::vector<int> out;
    return out;
}
```

### Solution

```cpp
#include <ranges>
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::vector<int> out;
    auto alerts = xs | std::views::filter([](int x) { return x > 4; })
                     | std::views::transform([](int x) { return x - 4; })
                     | std::views::take(3);
    for (int x : alerts) out.push_back(x);
    return out;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    return [x - 4 for x in xs if x > 4][:3]

def cases():
    return [{"xs": xs} for xs in [
        [], [4, -1], [3, 5, 4, 9, 5, 20], [4, 4, 4, 5], [6, 6], [9, 8, 7, 6],
        [-1] * 100 + [1000, 10, 20],
    ]]

def build():
    return Problem(slug="alerts", title="Extract the first three alerts", difficulty="medium",
                   summary="C++20, ranges, iterators", params=["xs"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto xs = gym::as<std::vector<int>>(args[0]);
        return gym::timed([&] { return solve(xs); });
    });
}
```

### Editorial
The limit counts qualifying readings. The result owns at most three integers. The pipeline takes linear time in the worst case and constant space for this fixed limit.

```cpp
#include <ranges>
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::vector<int> out;
    auto alerts = xs | std::views::filter([](int x) { return x > 4; })
                     | std::views::transform([](int x) { return x - 4; })
                     | std::views::take(3);
    for (int x : alerts) out.push_back(x);
    return out;
}
```

## Generic algorithms over any range
id: cpp_invoke
minutes: 6
summary: Write one algorithm for every container with ranges::begin/end, and call any callable with std::invoke.
concepts: std::invoke, pointers to members, forward_range, iterators

```cpp
#include <cassert>
#include <functional>
#include <iostream>
#include <list>
#include <ranges>
#include <string>
#include <vector>

struct Disk {
    std::string name;
    int used;
};

// how many elements have key(element) >= limit, for any range and any key
template <std::ranges::input_range R, class Key>
int count_at_least(R&& r, Key key, int limit) {
    int n = 0;
    for (auto it = std::ranges::begin(r); it != std::ranges::end(r); ++it) {
        if (std::invoke(key, *it) >= limit) ++n;   // a lambda or a pointer to member
    }
    return n;
}

// an iterator to the first element with the smallest key, or end
template <std::ranges::forward_range R, class Key>
auto min_by(R&& r, Key key) {
    auto best = std::ranges::begin(r);
    for (auto it = best; it != std::ranges::end(r); ++it) {
        if (std::invoke(key, *it) < std::invoke(key, *best)) best = it;   // strict: ties keep the first
    }
    return best;
}

int main() {
    std::vector<Disk> disks{{"sda", 80}, {"sdb", 35}, {"sdc", 35}};
    assert(count_at_least(disks, &Disk::used, 50) == 1);
    assert(min_by(disks, &Disk::used)->name == "sdb");

    std::list<std::string> words{"fast", "io", "gpu"};
    auto length = [](const std::string& w) { return static_cast<int>(w.size()); };
    assert(count_at_least(words, length, 3) == 2);
    assert(*min_by(words, length) == "io");

    std::vector<Disk> none;
    assert(min_by(none, &Disk::used) == none.end());   // empty: begin == end
    std::cout << min_by(disks, &Disk::used)->name << '\n';
}
```

The program prints `sdb`.

A generic algorithm takes the range and the operation as template parameters. `std::ranges::begin(r)` and `std::ranges::end(r)` work on containers, arrays and views alike. Constrain the range with the weakest concept that works: `input_range` when you walk once, `forward_range` when you keep an old iterator (like `best`) and come back to it.

`std::invoke(f, x)` calls `f(x)` for a function or lambda, and reads `x.*f` when `f` is a pointer to a data member such as `&Disk::used`. That lets callers pass either, the same way `std::ranges` algorithms accept projections.

Returning an iterator instead of a value handles the empty range (return `end`) and lets the caller modify the element. Starting `best` at `begin` before the loop costs one redundant comparison and makes an empty range work without a special case. With `<` rather than `<=`, the first of several equal keys wins.

## Write a generic max_by
id: max_by
difficulty: medium
minutes: 18
concepts: templates, concepts, invoke, iterators

Write `template <std::ranges::forward_range R, class Key> auto max_by(R&& r, Key key)` that returns an iterator to the **first** element with the largest `key(element)`, or `end` for an empty range. `key` may be a lambda or a pointer to member: use `std::invoke(key, element)`.

The grader calls it on a `std::vector<int>` with a lambda, on `std::vector<Host>` with `&Host::load`, and on a `std::list<std::string>` with a lambda returning the length.

### Hints
- `auto best = std::ranges::begin(r);` then walk with `for (auto it = best; it != std::ranges::end(r); ++it)`.
- Replace `best` only on a strictly greater key, so the first maximum wins.
- `std::invoke(key, *it)` works for lambdas and `&Host::load` alike.

### Starter
```cpp
#include <functional>
#include <iterator>
#include <ranges>

template <std::ranges::forward_range R, class Key>
auto max_by(R&& r, Key key) {
    return std::ranges::begin(r);
}
```

### Solution
```cpp
#include <functional>
#include <iterator>
#include <ranges>

template <std::ranges::forward_range R, class Key>
auto max_by(R&& r, Key key) {
    auto best = std::ranges::begin(r);
    auto end = std::ranges::end(r);
    if (best == end) return best;
    auto best_key = std::invoke(key, *best);
    for (auto it = std::next(best); it != end; ++it) {
        auto k = std::invoke(key, *it);
        if (best_key < k) {
            best = it;
            best_key = k;
        }
    }
    return best;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(nums, hosts, words):
    def first_max(xs, key):
        if not xs:
            return -1
        best = 0
        for i, x in enumerate(xs):
            if key(x) > key(xs[best]):
                best = i
        return best
    return [first_max(nums, lambda x: -abs(x)), first_max(hosts, lambda h: h[1]), first_max(words, len)]

CASES = [
        [[3, -1, 1, 0, 0], [["a", 2], ["b", 7], ["c", 7]], ["db", "cache", "queue"]],
        [[], [], []],
        [[5], [["x", -1]], [""]],
        [[-2, 2, -1, 1], [["a", 1], ["b", 0]], ["aa", "bb", "a"]],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['nums', 'hosts', 'words'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='max_by', title='Write a generic max_by', difficulty='medium',
                   summary='templates, concepts, invoke, iterators', params=['nums', 'hosts', 'words'], reference=reference,
                   functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include <list>
#include <string>
#include <vector>
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto nums = gym::as<std::vector<int>>(args[0]);
        auto hosts = gym::as<std::vector<std::pair<std::string, int>>>(args[1]);
        auto words = gym::as<std::vector<std::string>>(args[2]);
        return gym::timed([&] { return [&] {
            struct Host { std::string name; int load; };
            std::vector<Host> hs;
            for (auto& [n, l] : hosts) hs.push_back({n, l});
            std::list<std::string> ws(words.begin(), words.end());
            auto i = max_by(nums, [](int x) { return -(x < 0 ? -x : x); });
            auto h = max_by(hs, &Host::load);
            auto w = max_by(ws, [](const std::string& s) { return s.size(); });
            return std::vector<long long>{
                i == nums.end() ? -1 : static_cast<long long>(i - nums.begin()),
                h == hs.end() ? -1 : static_cast<long long>(h - hs.begin()),
                w == ws.end() ? -1 : static_cast<long long>(std::distance(ws.begin(), w))};
        }(); });
    });
}
```

### Editorial
A forward range can be traversed more than once, which `max_by` doesn't strictly need but makes returning an iterator meaningful. Caching `best_key` calls `key` once per element. `std::invoke` is what makes `&Host::load` work: calling `key(x)` on a pointer to member doesn't compile. Use `<` on keys (not `>`), so only `operator<` is required of the key type, as the standard algorithms do.

## Sliding windows with a deque
id: cpp_sliding_window
minutes: 7
summary: Keep a running total for the last N units by adding at the back and removing at the front, including partial items.
concepts: std::deque, sliding windows, running totals, long long

```cpp
#include <cassert>
#include <deque>
#include <iostream>
#include <utility>
#include <vector>

int main() {
    // bytes received per request; keep the total of the last 3 requests
    std::vector<int> sizes{400, 100, 700, 200, 900};
    std::deque<int> last;
    long long sum = 0;
    std::vector<long long> totals;
    for (int s : sizes) {
        last.push_back(s);
        sum += s;
        if (last.size() > 3) {
            sum -= last.front();                    // the oldest leaves the window
            last.pop_front();
        }
        totals.push_back(sum);
    }
    assert((totals == std::vector<long long>{400, 500, 1200, 1000, 1800}));

    // a window measured in units: the last 10 seconds of (seconds, errors) chunks
    std::deque<std::pair<int, int>> chunks;         // (seconds, errors in those seconds)
    int seconds = 0, errors = 0;
    for (auto [secs, errs] : std::vector<std::pair<int, int>>{{4, 8}, {5, 5}, {6, 12}}) {
        chunks.push_back({secs, errs});
        seconds += secs;
        errors += errs;
        while (seconds > 10) {                      // too much: trim the oldest chunk
            auto& [old_secs, old_errs] = chunks.front();
            int extra = seconds - 10;
            if (old_secs <= extra) {
                seconds -= old_secs;
                errors -= old_errs;
                chunks.pop_front();
            } else {                                // keep part of it, errors spread evenly
                int drop = old_errs * extra / old_secs;
                old_secs -= extra;
                old_errs -= drop;
                seconds -= extra;
                errors -= drop;
            }
        }
    }
    assert(seconds == 10 && errors == 16);
    std::cout << sum << ' ' << errors << '\n';
}
```

The program prints `1800 16`.

A sliding window keeps the newest items and an aggregate over them. Each item enters once at the back and leaves once at the front, so n items cost O(n) in total, while recomputing the sum over the window after every item costs O(n × window). `std::deque` gives O(1) `push_back`, `pop_front` and `front()`.

When the window is measured in units (seconds, shares, bytes) instead of items, the oldest item may be only partly inside. Remove whole items while the window is over its size, then shrink the front item by the excess, and adjust the aggregate by exactly the part removed. Taking a reference to `chunks.front()` lets you change it in place.

Use a type wide enough for the aggregate: a window of 100 000 items of 10⁷ each needs `long long`.

## Compute a rolling VWAP
id: vwap_window
difficulty: hard
minutes: 30
concepts: C++20, span, two pointers, integer overflow

A volume-weighted average price over the last `window` shares is a standard execution benchmark. Trades arrive in time order as `(price_ticks, qty)`. After each trade, report the VWAP of the most recent `window` shares traded so far. If the oldest contributing trade is only partly inside the window, count only that part. If fewer than `window` shares have traded, use all of them.

Return one `double` per trade, computed as `notional / shares` with the notional summed exactly as `long long`. Prices are up to 10⁷ ticks, quantities up to 10⁵ and there are up to 500 000 trades. The window can hold hundreds of thousands of one-share trades, so rescanning the window after each trade is too slow, and 32-bit notionals overflow.

With `window = 25` and trades `(100, 10) (101, 5) (99, 20)`, the results are 100, 100.333… and 99.4: the last 25 shares are 20 at 99 plus 5 of the 101 trade.

### Hints
- Keep a left index, the share count and the notional of trades from left to the current one.
- Drop the leftmost trade entirely while the remaining trades still cover `window` shares.
- What's left over is at most one partial trade at the left edge: subtract `excess × price[left]`.

### Starter
```cpp
#include <span>
#include <vector>

struct Trade {
    long long price;
    long long qty;
};

std::vector<double> rolling_vwap(std::span<const Trade> trades, long long window) {
    return {};
}
```

### Solution
```cpp
#include <cstddef>
#include <span>
#include <vector>

struct Trade {
    long long price;
    long long qty;
};

std::vector<double> rolling_vwap(std::span<const Trade> trades, long long window) {
    std::vector<double> out;
    out.reserve(trades.size());
    std::size_t left = 0;
    long long shares = 0, notional = 0;
    for (const Trade& t : trades) {
        shares += t.qty;
        notional += t.price * t.qty;
        while (shares - trades[left].qty >= window) {
            shares -= trades[left].qty;
            notional -= trades[left].price * trades[left].qty;
            ++left;
        }
        long long excess = shares > window ? shares - window : 0;
        out.push_back(static_cast<double>(notional - excess * trades[left].price) /
                      static_cast<double>(shares - excess));
    }
    return out;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(trades, window):
    out, left, shares, notional = [], 0, 0, 0
    for price, qty in trades:
        shares += qty
        notional += price * qty
        while shares - trades[left][1] >= window:
            shares -= trades[left][1]
            notional -= trades[left][0] * trades[left][1]
            left += 1
        excess = max(0, shares - window)
        out.append((notional - excess * trades[left][0]) / (shares - excess))
    return out


def brute(trades, window):
    out = []
    for i in range(len(trades)):
        need, notional, shares = window, 0, 0
        for price, qty in reversed(trades[: i + 1]):
            take = min(qty, need)
            notional, shares, need = notional + price * take, shares + take, need - take
            if need == 0:
                break
        out.append(notional / shares)
    return out


def big(seed, n=500_000, window=250_000, max_qty=1):
    # Unit quantities with a window of half the trades: a backward rescan per trade is ~10^11 steps.
    rng = random.Random(seed)
    price, trades = 5_000_000, []
    for _ in range(n):
        price = min(10_000_000, max(1, price + rng.randrange(-500, 501)))
        trades.append([price, rng.randrange(1, max_qty + 1)])
    return {"trades": trades, "window": window}


def cases():
    fixed = [
        ([], 10),
        ([[100, 10], [101, 5], [99, 20]], 25),
        ([[100, 10]], 1),
        ([[100, 10], [200, 10]], 10),
        ([[100, 10], [200, 10]], 15),
        ([[7, 3], [9, 3], [11, 3]], 1000),
        ([[10_000_000, 100_000]] * 3, 150_000),
    ]
    out = [{"trades": t, "window": w} for t, w in fixed]
    rng = random.Random(2)
    for k in range(30):
        trades = [[rng.randrange(1, 30), rng.randrange(1, 8)] for _ in range(rng.randrange(1, 25))]
        out.append({"trades": trades, "window": rng.randrange(1, 20), "_name": f"random {k}"})
    for c in out:
        want = brute(c["trades"], c["window"])
        assert all(abs(a - b) <= 1e-9 * max(1, abs(b)) for a, b in zip(reference(c["trades"], c["window"]), want))
    return out + [
        {**big(9, 100_000, 3_000_000, max_qty=100_000), "_name": "100k trades, large quantities"},
        {**big(10, 200_000, 100_000), "_name": "200k one-share trades, 100k-share window"},
    ]


def build():
    return Problem(slug="vwap_window", title="Compute a rolling VWAP", difficulty="hard",
                   summary="C++20, span, two pointers, integer overflow", params=["trades", "window"],
                   reference=reference, functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 40},
                   rtol=1e-9, atol=1e-9)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto raw = gym::as<std::vector<std::pair<long long, long long>>>(args[0]);
        auto window = gym::as<long long>(args[1]);
        std::vector<Trade> trades;
        for (auto [p, q] : raw) trades.push_back(Trade{p, q});
        return gym::timed([&] { return rolling_vwap(trades, window); });
    });
}
```

### Editorial
A two-pointer window over trades. The loop condition `shares - qty[left] >= window` drops the left trade only when the rest still covers the window, so afterwards the window holds at least `window` shares (or everything so far) and at most one partial trade at the left edge. Its unused part is `excess = shares − window`, strictly less than that trade's quantity.

Each trade enters and leaves once: O(n). Rescanning backwards from each trade is O(n × trades per window), which is billions of steps on the large case.

Overflow: `price * qty` reaches 10¹², and the running notional far more, so `int` wraps on the first large trade. `long long` holds 9.2 × 10¹⁸, enough for these bounds. In production you'd also assert the bound, or use `__int128`.

```cpp
#include <cstddef>
#include <span>
#include <vector>

struct Trade {
    long long price;
    long long qty;
};

std::vector<double> rolling_vwap(std::span<const Trade> trades, long long window) {
    std::vector<double> out;
    out.reserve(trades.size());
    std::size_t left = 0;
    long long shares = 0, notional = 0;
    for (const Trade& t : trades) {
        shares += t.qty;
        notional += t.price * t.qty;
        while (shares - trades[left].qty >= window) {
            shares -= trades[left].qty;
            notional -= trades[left].price * trades[left].qty;
            ++left;
        }
        long long excess = shares > window ? shares - window : 0;
        out.push_back(static_cast<double>(notional - excess * trades[left].price) /
                      static_cast<double>(shares - excess));
    }
    return out;
}
```

## Write your own iterator
id: cpp_iterators
minutes: 10
summary: Iterator categories, begin and end, the members a forward iterator needs, sentinels, and checking them with iterator concepts.
concepts: iterators, iterator categories, begin/end, sentinels, std::forward_iterator, range-for

```cpp
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <iostream>
#include <iterator>
#include <ranges>
#include <vector>

class Countdown {                                // a range of n, n-1, ..., 1 that stores nothing
public:
    explicit Countdown(int n) : n_(n) {}

    class iterator {
    public:
        using value_type = int;                  // what the algorithms ask for
        using difference_type = std::ptrdiff_t;

        iterator() = default;                    // forward iterators are default-constructible
        explicit iterator(int v) : v_(v) {}
        int operator*() const { return v_; }
        iterator& operator++() { --v_; return *this; }          // pre-increment
        iterator operator++(int) { iterator old = *this; --v_; return old; }   // post-increment
        bool operator==(const iterator&) const = default;       // != comes for free in C++20
    private:
        int v_ = 0;
    };

    iterator begin() const { return iterator(n_); }
    iterator end() const { return iterator(0); }  // one past the last element
private:
    int n_;
};

static_assert(std::forward_iterator<Countdown::iterator>);
static_assert(std::ranges::forward_range<Countdown>);

int main() {
    std::vector<int> seen;
    for (int x : Countdown(4)) seen.push_back(x);           // range-for calls begin() and end()
    assert((seen == std::vector<int>{4, 3, 2, 1}));

    Countdown c(5);
    assert(std::ranges::distance(c) == 5);
    assert(*std::ranges::find(c, 2) == 2);                 // standard algorithms work on it
    auto evens = c | std::views::filter([](int x) { return x % 2 == 0; });
    for (int x : evens) std::cout << x << ' ';

    std::vector<int> v{10, 20, 30};
    auto it = v.begin();                          // a random-access iterator: + n, - n, it[n]
    assert(*(it + 2) == 30 && v.end() - v.begin() == 3);
    std::cout << *std::prev(v.end()) << '\n';
}
```

The program prints `4 2 30`.

A range-for loop is shorthand for `for (auto it = r.begin(); it != r.end(); ++it) { auto x = *it; ... }`. Anything with `begin()` and `end()` returning iterators works in it, and in every standard algorithm.

An **iterator** generalizes a pointer: `*it` reads the current element, `++it` moves to the next, `==` compares positions. `end()` is one past the last element. Iterators come in **categories** by what they support:

| Category | Adds | Example |
|---|---|---|
| input | read once, `++` | `std::istream_iterator` |
| forward | multi-pass, default-constructible, `==` | `std::forward_list`, `unordered_map` |
| bidirectional | `--` | `std::list`, `std::map` |
| random access | `+ n`, `- n`, `<`, `it[n]` | `std::deque` |
| contiguous | elements adjacent in memory | `std::vector`, `std::array`, `std::string` |

Algorithms require a minimum category: `std::sort` needs random access, `std::reverse` bidirectional, `std::find` input. A C++20 iterator states its `value_type` and `difference_type`, and `static_assert(std::forward_iterator<It>)` checks the rest; the error message names the missing piece.

Iterators can also generate values (like `Countdown`) or walk external structure. In C++20 `end()` may return a different type, a **sentinel**, that compares equal to the iterator when the range is done, such as "the next character is `'\0'`".

## Iterate in fixed-size batches
id: batches
difficulty: medium
minutes: 22
concepts: custom iterators, std::span, forward_iterator, range-for

A writer sends rows to a database in batches of at most `n`. Write a range `class Batches` over a `std::vector<int>`:

- `Batches(const std::vector<int>& rows, std::size_t n)`, `n ≥ 1`. It must not copy the rows.
- `begin()` and `end()` return an iterator whose `*it` is a `std::span<const int>` of the next batch: `n` rows, except possibly fewer in the last one. No rows means no batches.
- The iterator must satisfy `std::forward_iterator`, so range-for, `std::ranges::distance` and `std::ranges::next` work on it.

`{1, 2, 3, 4, 5}` with `n = 2` gives `{1, 2}`, `{3, 4}`, `{5}`.

The grader also checks the iterator concept at compile time, counts batches with `std::ranges::distance` and walks 10 million rows.

### Hints
- The iterator holds a pointer to the current batch's first row, the end of the data and `n`. `*it` is `std::span<const int>(cur, std::min(n, end - cur))`.
- `++it` moves `cur` forward by `min(n, end - cur)`, so the last increment lands exactly on `end`.
- Declare `using value_type = std::span<const int>; using difference_type = std::ptrdiff_t;`, a default constructor, both increments and a defaulted `operator==`.

### Starter
```cpp
#include <cstddef>
#include <span>
#include <vector>

class Batches {
public:
    Batches(const std::vector<int>& rows, std::size_t n) {}
};
```

### Solution
```cpp
#include <algorithm>
#include <cstddef>
#include <span>
#include <vector>

class Batches {
public:
    class iterator {
    public:
        using value_type = std::span<const int>;
        using difference_type = std::ptrdiff_t;

        iterator() = default;
        iterator(const int* cur, const int* end, std::size_t n) : cur_(cur), end_(end), n_(n) {}

        std::span<const int> operator*() const { return {cur_, step()}; }
        iterator& operator++() { cur_ += step(); return *this; }
        iterator operator++(int) { iterator old = *this; ++*this; return old; }
        bool operator==(const iterator& o) const { return cur_ == o.cur_; }

    private:
        std::size_t step() const { return std::min(n_, static_cast<std::size_t>(end_ - cur_)); }
        const int* cur_ = nullptr;
        const int* end_ = nullptr;
        std::size_t n_ = 1;
    };

    Batches(const std::vector<int>& rows, std::size_t n)
        : first_(rows.data()), last_(rows.data() + rows.size()), n_(n) {}

    iterator begin() const { return {first_, last_, n_}; }
    iterator end() const { return {last_, last_, n_}; }

private:
    const int* first_;
    const int* last_;
    std::size_t n_;
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(rows, n, summary):
    if summary:
        count = (len(rows) + n - 1) // n
        return [count, sum(rows[i] * (i // n + 1) for i in range(len(rows))) % 1_000_000_007]
    return [rows[i:i + n] for i in range(0, len(rows), n)]


def big(rows=10_000_000):
    return {"rows": [i % 1000 for i in range(rows)], "n": 4096, "summary": True}

CASES = [
        [[1, 2, 3, 4, 5], 2, False],
        [[1, 2, 3, 4], 2, False],
        [[], 3, False],
        [[7], 1, False],
        [[1, 2, 3], 10, False],
        [[1, 2, 3, 4, 5, 6, 7], 3, True],
        [list(range(1000)), 7, True],
        [[], 5, True],
]


def cases():
    return [dict(zip(['rows', 'n', 'summary'], c)) for c in CASES] + [{**big(1_000_000), "_name": "1 million rows"}]


def build():
    return Problem(slug='batches', title='Iterate in fixed-size batches', difficulty='medium',
                   summary='custom iterators, std::span, forward_iterator, range-for', params=['rows', 'n', 'summary'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <iterator>
#include <ranges>
#include "gym_io.hpp"
#include "solution.cpp"

static_assert(std::forward_iterator<decltype(std::declval<const Batches&>().begin())>,
              "Batches::begin() must return a forward iterator");

int main() {
    return gym::serve([](const gym::Json& args) {
        auto rows = gym::as<std::vector<int>>(args[0]);
        auto n = gym::as<long long>(args[1]);
        auto summary = gym::as<bool>(args[2]);
        return gym::timed([&] {
            const Batches b(rows, static_cast<std::size_t>(n));
            if (!summary) {
                std::vector<std::vector<int>> out;
                for (std::span<const int> batch : b) out.emplace_back(batch.begin(), batch.end());
                return gym::Raw{gym::dump(out)};
            }
            long long count = std::ranges::distance(b.begin(), b.end());
            long long check = 0, k = 0;
            for (auto it = b.begin(); it != b.end(); it++) {
                ++k;
                for (int x : *it) check = (check + static_cast<long long>(x) * k) % 1'000'000'007;
            }
            bool same = std::ranges::next(b.begin(), count) == b.end();
            if (auto it = b.begin(); count > 0) same = same && it++ == b.begin() && it == std::ranges::next(b.begin());
            return gym::Raw{"[" + gym::dump(same ? count : -1LL) + "," + gym::dump(check) + "]"};
        });
    });
}
```

### Editorial
The range stores two pointers and a size, so building it copies nothing, and each `*it` is a `std::span`, a view into the caller's vector. The only arithmetic is the step `min(n, end - cur)`: using a plain `cur + n` would step past the end on the last partial batch, forming an out-of-range pointer (undefined even if never read) and never comparing equal to `end()`. Equality compares only the position, which is what `==` must mean for iterators over the same range. C++23's `std::views::chunk(rows, n)` does exactly this; writing it once shows what the concept requirements are for.

# 15 · Files, streams and time
Read and write files, process any stream, and handle durations and dates with chrono.

## Files, streams and the filesystem
id: cpp_files
minutes: 10
summary: Read and write files with fstream, process any stream line by line, and walk directories with std::filesystem.
concepts: fstream, istream, ostream, getline, filesystem, path, error_code

```cpp
#include <cassert>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <system_error>

namespace fs = std::filesystem;

int count_errors(std::istream& in) {             // works on a file, std::cin or a string
    int n = 0;
    for (std::string line; std::getline(in, line);) {
        if (line.find(" ERROR ") != std::string::npos) ++n;
    }
    return n;
}

int main() {
    fs::path dir = fs::temp_directory_path() / "cpp-course-files";
    fs::remove_all(dir);
    fs::create_directories(dir / "logs");

    {
        std::ofstream out(dir / "logs" / "app.log");   // opens (creates) for writing
        out << "10:00 INFO start\n10:01 ERROR disk full\n10:02 ERROR retry\n";
    }                                            // closed and flushed by the destructor

    std::ifstream in(dir / "logs" / "app.log");
    if (!in) { std::cerr << "cannot open\n"; return 1; }   // always check that it opened
    assert(count_errors(in) == 2);

    std::istringstream fake("a ERROR b\nok\n");
    assert(count_errors(fake) == 1);             // the same function, tested without a file

    std::ofstream(dir / "logs" / "old.log.1") << "x";
    std::ofstream(dir / "notes.txt") << "hello";
    std::map<std::string, int> by_ext;
    for (const auto& entry : fs::recursive_directory_iterator(dir)) {
        if (entry.is_regular_file()) ++by_ext[entry.path().extension().string()];
    }
    assert(by_ext[".log"] == 1 && by_ext[".1"] == 1 && by_ext[".txt"] == 1);

    fs::path p = "/var/log/nginx/access.log.gz";
    assert(p.filename() == "access.log.gz" && p.stem() == "access.log" && p.extension() == ".gz");
    assert(p.parent_path() == "/var/log/nginx");
    assert(fs::file_size(dir / "notes.txt") == 5);

    std::error_code ec;                          // the non-throwing overloads report through ec
    auto size = fs::file_size(dir / "missing", ec);
    assert(ec && size == static_cast<std::uintmax_t>(-1));
    fs::remove_all(dir);
    std::cout << by_ext.size() << " extensions\n";
}
```

The program prints `3 extensions`.

`std::ifstream` reads and `std::ofstream` writes; both are streams, so `>>`, `<<` and `std::getline` work on them exactly as on `std::cin` and string streams. Write your processing functions against `std::istream&` and `std::ostream&`: the same code reads a file, standard input or a test string. The file is closed when the stream is destroyed. Check `if (!in)` after opening: a missing file doesn't throw, it just reads nothing.

`std::getline(in, line)` in the loop condition is the standard way to read line by line; it stops at the end of the input and strips the `'\n'`. Avoid `while (!in.eof())`, which runs the body once more after the last line.

`std::filesystem` (C++17) handles paths and directories portably. `path` joins with `/`, and `filename`, `stem`, `extension` and `parent_path` split a path without string surgery. Most functions throw `fs::filesystem_error` on failure; each also has an overload taking `std::error_code&` that reports instead. For binary data, open with `std::ios::binary` and use `read`/`write` with a byte count.

## Summarize a CSV stream
id: csv_report
difficulty: medium
minutes: 22
concepts: istream, ostream, getline, iomanip, std::map, validation

A nightly job reads request logs as CSV and writes a per-service report. Write `void solve(std::istream& in, std::ostream& out)`.

Input: a header line, then rows `service,latency_ms,status`, one per line. A row is valid if it has exactly three fields, the service is non-empty, `latency_ms` is a non-negative integer (digits only) and `status` is a three-digit number from 100 to 599. Skip invalid rows.

Output: one line per service, sorted by name:

```text
service count avg_ms error_rate
```

where `avg_ms` is the mean latency with one decimal and `error_rate` is the percentage of statuses ≥ 500 with one decimal and a `%` sign, fields separated by single spaces. Then a last line `skipped N`.

Input:

```text
service,latency_ms,status
api,120,200
db,30,500
api,81,503
api,x,200
cache,5
```

Output:

```text
api 2 100.5 50.0%
db 1 30.0 100.0%
skipped 2
```

### Hints
- `std::getline(in, line)` once for the header, then in a loop. Split each line on `,` with `std::getline` on an `std::istringstream`, and count the fields.
- `out << std::fixed << std::setprecision(1) << avg` prints one decimal. Use `long long` for latency sums.

### Starter
```cpp
#include <istream>
#include <ostream>

void solve(std::istream& in, std::ostream& out) {
}
```

### Solution
```cpp
#include <iomanip>
#include <istream>
#include <map>
#include <ostream>
#include <sstream>
#include <string>
#include <vector>

namespace {
bool digits(const std::string& s) {
    if (s.empty() || s.size() > 12) return false;
    for (char c : s) if (c < '0' || c > '9') return false;
    return true;
}

struct Stats {
    long long count = 0, latency = 0, errors = 0;
};
}

void solve(std::istream& in, std::ostream& out) {
    std::map<std::string, Stats> by_service;
    long long skipped = 0;
    std::string line;
    std::getline(in, line);                       // header
    while (std::getline(in, line)) {
        std::vector<std::string> f;
        std::istringstream row(line);
        for (std::string field; std::getline(row, field, ',');) f.push_back(field);
        if (!line.empty() && line.back() == ',') f.push_back("");
        if (f.size() != 3 || f[0].empty() || !digits(f[1]) || f[2].size() != 3 || !digits(f[2])) {
            ++skipped;
            continue;
        }
        int status = std::stoi(f[2]);
        if (status < 100 || status > 599) {
            ++skipped;
            continue;
        }
        Stats& s = by_service[f[0]];
        ++s.count;
        s.latency += std::stoll(f[1]);
        s.errors += status >= 500;
    }
    out << std::fixed << std::setprecision(1);
    for (const auto& [name, s] : by_service) {
        out << name << ' ' << s.count << ' ' << static_cast<double>(s.latency) / s.count << ' '
            << 100.0 * s.errors / s.count << "%\n";
    }
    out << "skipped " << skipped << '\n';
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(text):
    stats, skipped = {}, 0
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in lines[1:]:
        f = line.split(",")
        if (len(f) != 3 or not f[0] or not f[1].isascii() or not f[1].isdigit() or len(f[1]) > 12
                or len(f[2]) != 3 or not f[2].isascii() or not f[2].isdigit() or not 100 <= int(f[2]) <= 599):
            skipped += 1
            continue
        s = stats.setdefault(f[0], [0, 0, 0])
        s[0] += 1
        s[1] += int(f[1])
        s[2] += int(f[2]) >= 500
    out = [f"{k} {c} {lat / c:.1f} {100.0 * e / c:.1f}%" for k, (c, lat, e) in sorted(stats.items())]
    return "\n".join(out + [f"skipped {skipped}"]) + "\n"


def rand_csv(seed, n):
    rng = random.Random(seed)
    rows = ["service,latency_ms,status"]
    for _ in range(n):
        r = rng.random()
        if r < 0.85:
            rows.append(f"{rng.choice(['api', 'db', 'auth', 'Api', 'cache-2'])},{rng.randrange(0, 5000)},"
                        f"{rng.choice([200, 201, 404, 500, 503, 302])}")
        else:
            rows.append(rng.choice(["api,,200", "api,10", "api,10,200,x", ",10,200", "api,-5,200", "api,10,2000",
                                    "api,10,099", "api,1.5,200", "api,10,600", "", "api,10,20x"]))
    return "\n".join(rows) + "\n"


def big():
    return {"text": rand_csv(42, 500_000)}

CASES = [
        ["service,latency_ms,status\napi,120,200\ndb,30,500\napi,81,503\napi,x,200\ncache,5\n"],
        ["service,latency_ms,status\n"],
        [""],
        ["service,latency_ms,status\napi,1,200"],
        ["service,latency_ms,status\napi,1,200,\napi,2,\n,3,200\napi,0,599\napi,0,100\n"],
        ["service,latency_ms,status\nx,1,500\nx,0,200\nx,0,200\n"],
        ["service,latency_ms,status\nx,999999999999,200\nx,999999999999,200\n"],
]


def cases():
    return [dict(zip(['text'], c)) for c in CASES] + [{"text": rand_csv(s, 200)} for s in range(4)] + [
        {**big(), "_name": "500k rows"}]


def build():
    return Problem(slug='csv_report', title='Summarize a CSV stream', difficulty='medium',
                   summary='istream, ostream, getline, iomanip, std::map, validation', params=['text'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <sstream>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        return gym::timed([&] {
            std::istringstream in(text);
            std::ostringstream out;
            solve(in, out);
            return out.str();
        });
    });
}
```

### Editorial
Writing the function against `std::istream&` and `std::ostream&` is what makes it testable: the grader passes string streams, the real job passes an `std::ifstream` and `std::cout`. Splitting with `std::getline(row, field, ',')` drops a trailing empty field (`"api,1,200,"` yields three fields), so the solution adds it back; a hand-written split on `find(',')` avoids that special case. `std::map` sorts the services, `long long` keeps the latency sum safe, and `std::fixed << std::setprecision(1)` matches Python's `:.1f`, both rounding the exact binary value of the double. An empty input has no header: `getline` fails, the loop never runs and the report is just `skipped 0`.

## Seek: read only the part you need
id: cpp_seek
minutes: 7
summary: Move around a file with seekg and tellg, read blocks of bytes, and recover a stream that hit the end.
concepts: seekg, tellg, read, gcount, stream state, binary mode

```cpp
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

int main() {
    auto path = std::filesystem::temp_directory_path() / "cpp-course-seek.txt";
    std::ofstream(path, std::ios::binary) << "header\nrow 1\nrow 2\nrow 3\n";

    std::ifstream in(path, std::ios::binary);        // binary: positions are byte offsets on every system
    in.seekg(0, std::ios::end);
    const std::streamoff size = in.tellg();          // the position at the end is the size
    assert(size == 25);

    in.seekg(size - 6);                              // jump: nothing before it is read
    std::string block(6, '\0');
    in.read(block.data(), 6);
    assert(in.gcount() == 6 && block == "row 3\n");

    std::string rest;
    assert(!std::getline(in, rest) && in.eof());     // at the end: the stream is now in a failed state
    in.clear();                                      // without this, every later call does nothing
    in.seekg(7);
    std::getline(in, rest);
    std::cout << size << ' ' << rest << '\n';
    in.close();
    std::filesystem::remove(path);
}
```

The program prints `25 row 1`.

A file stream has a position. `tellg()` reads it, and `seekg(offset)` or `seekg(offset, std::ios::end)` changes it. Seeking costs the same wherever you go, so the end of a 10 GB file is as close as its start. That makes tools like `tail`, database pages and archive indexes possible. The next read fetches one buffer from the new position.

- **`read(p, n)`** reads up to `n` raw bytes. If the file ends first it sets both `eof` and `fail`; `gcount()` says how many bytes arrived.
- **State.** After a read hits the end, the stream stays failed and later reads do nothing until `clear()`. Since C++11 `seekg` clears `eof` by itself but not `fail`, so call `clear()` first.
- **Not every stream can seek.** On a pipe or a terminal `tellg()` returns -1.

To search a file **backwards**, read it in blocks: seek to `size - 64 KiB`, read 64 KiB, scan the block from its end, and step back by another block if needed. Reading single bytes backwards works too, but each seek drops the stream's buffer, so every byte costs a system call.

## Show the last lines of a huge log
id: tail_log
difficulty: medium
minutes: 25
concepts: seekg, tellg, read, block I/O, edge cases

Write `std::vector<std::string> tail(std::istream& in, std::size_t n)`, which returns the last `n` lines of a log in file order, like `tail -n`.

- Lines end with `\n`. The last line may lack it. A `\n` at the very end doesn't start another, empty line.
- Empty lines count. If there are fewer than `n` lines, return all of them.
- The stream is seekable. Don't rely on where it is positioned at the start.

One hidden log is 16 GB long (the grader generates it on the fly) and is asked for its last 1000 lines. Reading more than 4 MB of it fails the case, so start from the end.

### Hints
- `in.seekg(0, std::ios::end)` and `in.tellg()` give the size. Return early when the log is empty or `n` is 0.
- Look for the newline **before** the first wanted line. Going backwards from the end, skip the very last character (a final `\n` ends a line, it doesn't separate two) and stop at the `n`-th newline you meet.
- Read blocks of 64 KiB with `read`. When you know where the first line starts, `clear()`, seek there and use `std::getline`.

### Starter
```cpp
#include <cstddef>
#include <istream>
#include <string>
#include <vector>

std::vector<std::string> tail(std::istream& in, std::size_t n) {
    return {};
}
```

### Solution
```cpp
#include <algorithm>
#include <cstddef>
#include <ios>
#include <istream>
#include <string>
#include <vector>

std::vector<std::string> tail(std::istream& in, std::size_t n) {
    in.clear();
    in.seekg(0, std::ios::end);
    const std::streamoff size = in.tellg();
    if (size <= 0 || n == 0) return {};

    constexpr std::streamoff kBlock = 64 * 1024;
    std::string block;
    std::streamoff start = 0;                        // where the first wanted line begins
    std::size_t seen = 0;
    for (std::streamoff end = size - 1; end > 0 && start == 0;) {   // [0, end) is still to be searched
        const std::streamoff begin = std::max<std::streamoff>(0, end - kBlock);
        block.resize(static_cast<std::size_t>(end - begin));
        in.seekg(begin);
        in.read(block.data(), end - begin);
        for (std::size_t i = block.size(); i-- > 0;) {
            if (block[i] == '\n' && ++seen == n) {
                start = begin + static_cast<std::streamoff>(i) + 1;
                break;
            }
        }
        end = begin;
    }

    in.clear();
    in.seekg(start);
    std::vector<std::string> lines;
    for (std::string line; lines.size() < n && std::getline(in, line);) lines.push_back(line);
    return lines;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

HUGE = 1_000_000_000  # lines of 16 bytes


def reference(text, n, huge):
    if huge:
        return [[f"line {i:010d}" for i in range(huge - n, huge)], True]
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return [lines[max(0, len(lines) - n):] if n else [], True]


long_line = "x" * 70_000
CASES = [
    ["a\nb\nc\n", 2],
    ["a\nb\nc", 2],
    ["a\nb\n", 5],
    ["", 3],
    ["\n", 1],
    ["\n\n\n", 2],
    ["a\n\n\nb\n\n", 3],
    ["a\nb\n", 0],
    ["only", 1],
    ["one\r\ntwo\r\n", 1],
    ["a\nb\nc\n", 3],
    ["\na", 1],
    ["\na", 2],
    ["first\n" + long_line + "\nlast\n", 2],
    ["".join(f"row {i}\n" for i in range(20_000)), 15_000],
    # A line feed at every other byte, so one of these has it on the edge of a block of any even size.
    ["".join(f"{i % 10}\n" for i in range(50_000)), 49_993],
    ["".join(f"{i % 10}\n" for i in range(50_000)) + "7", 49_993],
]


def cases():
    return [{"text": t, "n": n, "huge": 0} for t, n in CASES] + [
        {"text": "", "n": 1000, "huge": HUGE, "_name": "last 1000 lines of a 16 GB log"},
        {"text": "", "n": 1, "huge": HUGE, "_name": "last line of a 16 GB log"}]


def build():
    return Problem(slug="tail_log", title="Show the last lines of a huge log", difficulty="medium",
                   summary="seekg, tellg, read, block I/O, edge cases", params=["text", "n", "huge"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <streambuf>
#include "gym_io.hpp"
#include "solution.cpp"

// A seekable log that isn't stored anywhere: a given text, or `huge` generated lines of 16 bytes.
class LogBuffer : public std::streambuf {
public:
    LogBuffer(std::string text, long long huge)
        : text_(std::move(text)), huge_(huge), size_(huge ? huge * 16 : static_cast<long long>(text_.size())) {}
    long long bytes_read() const { return bytes_read_; }

protected:
    int_type underflow() override {
        if (gptr() < egptr()) return traits_type::to_int_type(*gptr());
        if (next_ >= size_) return traits_type::eof();
        long long n = std::min<long long>(sizeof(chunk_), size_ - next_);
        if (huge_) {
            char line[17];
            for (long long i = 0; i < n;) {
                std::snprintf(line, sizeof(line), "line %010lld\n", (next_ + i) / 16);
                long long skip = (next_ + i) % 16, take = std::min(16 - skip, n - i);
                std::memcpy(chunk_ + i, line + skip, take);
                i += take;
            }
        } else {
            std::memcpy(chunk_, text_.data() + next_, n);
        }
        next_ += n;
        bytes_read_ += n;
        if (huge_ && bytes_read_ > 4'000'000) throw std::runtime_error("read more than 4 MB of a 16 GB log");
        setg(chunk_, chunk_, chunk_ + n);
        return traits_type::to_int_type(*gptr());
    }
    pos_type seekoff(off_type off, std::ios_base::seekdir dir, std::ios_base::openmode) override {
        long long here = next_ - (egptr() - gptr());
        long long to = off + (dir == std::ios_base::beg ? 0 : dir == std::ios_base::cur ? here : size_);
        if (to < 0 || to > size_) return pos_type(off_type(-1));
        if (to != here) {
            next_ = to;
            setg(nullptr, nullptr, nullptr);
        }
        return pos_type(to);
    }
    pos_type seekpos(pos_type pos, std::ios_base::openmode mode) override {
        return seekoff(off_type(pos), std::ios_base::beg, mode);
    }

private:
    std::string text_;
    long long huge_, size_, next_ = 0, bytes_read_ = 0;
    char chunk_[4096];
};

int main() {
    return gym::serve([](const gym::Json& args) {
        LogBuffer buffer(gym::as<std::string>(args[0]), gym::as<long long>(args[2]));
        auto n = gym::as<std::size_t>(args[1]);
        std::istream in(&buffer);
        in.get();                                        // the stream doesn't start at the beginning
        return gym::timed([&] {
            auto lines = tail(in, n);
            bool cheap = buffer.bytes_read() <= 4'000'000 || !gym::as<long long>(args[2]);
            return gym::Raw{"[" + gym::dump(lines) + "," + gym::dump(cheap) + "]"};
        });
    });
}
```

### Editorial
The work depends on what is returned, not on the size of the file: blocks are read from the end until enough newlines have gone by, then the wanted part is read once more, forwards.

The edge cases are all about the last character. A final `\n` ends the last line, so the search starts just before it: that's `end = size - 1`. If the last line has no `\n`, that same start skips an ordinary character, which can't be a separator, so one rule covers both. When fewer than `n` newlines are found, `start` stays 0 and the whole file is returned.

Common wrong turns: reading every line and keeping the last `n` in a deque (correct, and hopeless on 16 GB); seeking back one byte at a time (a buffer refill per byte); and forgetting `clear()` after a read reached the end, which makes the final loop return nothing. Real `tail -f` keeps the file open and polls or watches for growth from there.

## Durations, clocks and dates with chrono
id: cpp_chrono
minutes: 10
summary: Typed durations, time points, steady vs system clocks, rounding with floor, calendar dates, and timing code.
concepts: chrono, duration, time_point, steady_clock, system_clock, floor, year_month_day

```cpp
#include <cassert>
#include <chrono>
#include <iostream>
#include <thread>

using namespace std::chrono_literals;            // 5s, 250ms, 2h, ...
namespace ch = std::chrono;

int main() {
    ch::milliseconds timeout = 2s + 250ms;       // units convert implicitly when no precision is lost
    assert(timeout.count() == 2250);
    auto secs = ch::duration_cast<ch::seconds>(timeout);   // lossy: explicit, truncates toward zero
    assert(secs == 2s);
    assert(ch::floor<ch::seconds>(-1500ms) == -2s);        // floor rounds down, even for negatives
    assert(ch::duration_cast<ch::seconds>(-1500ms) == -1s);
    // ch::seconds bad = 1500ms;                 // error: would lose precision

    auto start = ch::steady_clock::now();        // steady: never jumps; use it to measure
    std::this_thread::sleep_for(20ms);
    auto took = ch::steady_clock::now() - start;
    assert(took >= 20ms);

    ch::sys_time<ch::milliseconds> t{1'700'000'123'456ms};   // a UTC instant: ms since 1970-01-01
    ch::sys_days day = ch::floor<ch::days>(t);
    ch::year_month_day ymd{day};                  // civil date, C++20
    assert(ymd == ch::year{2023} / 11 / 14);
    auto into_day = t - day;                      // time since midnight
    ch::hh_mm_ss hms{ch::floor<ch::seconds>(into_day)};
    assert(hms.hours() == 22h && hms.minutes() == 15min && hms.seconds() == 23s);

    auto minute = ch::floor<ch::minutes>(t);      // bucket by minute
    assert(t - minute == 23456ms);
    auto next_week = day + ch::weeks{1};
    std::cout << int(ymd.year()) << '-' << unsigned(ymd.month()) << '-' << unsigned(ymd.day()) << ' '
              << ch::year_month_day{next_week}.day() << '\n';
}
```

The program prints `2023-11-14 21`.

A `std::chrono::duration` is a count with a unit in its type: `milliseconds{1500}` and `seconds{1}` are different types, and adding them gives the finer one. Conversions that could lose precision don't compile implicitly; say how to round with `duration_cast` (toward zero), `floor`, `ceil` or `round`. Never pass bare `int`s for times: `sleep_for(5)` doesn't compile, `sleep_for(5s)` reads itself.

A `time_point` is a duration since a clock's epoch. Use `steady_clock` to measure elapsed time (it never jumps when the system clock is corrected) and `system_clock` (`sys_time`) for real-world timestamps, which count UTC time since 1970 and ignore leap seconds.

C++20 adds calendar types: `sys_days` is a day-precision time point, `year_month_day` its civil date, `hh_mm_ss` splits a time of day. `floor<days>` and `floor<minutes>` are the right way to bucket timestamps, including those before 1970, where `duration_cast` would round the wrong way. Time zones (`zoned_time`) and `std::format("{:%F %T}", t)` arrived later in the libraries (GCC 13-14).

## Split user activity into sessions
id: session_split
difficulty: easy
minutes: 14
concepts: chrono, sys_time, floor, year_month_day, durations

Product analytics groups a user's events into sessions: a new session starts when more than `idle` minutes pass since the previous event. Write:

```cpp
using Ms = std::chrono::sys_time<std::chrono::milliseconds>;
struct Session { Ms start; Ms end; };
std::vector<Session> solve(const std::vector<Ms>& events, std::chrono::minutes idle);
```

`events` is sorted (equal timestamps possible). A gap of exactly `idle` stays in the same session. Return the sessions in order, each with its first and last event time.

The grader prints each session as `[start_ms, seconds, "YYYY-MM-DD"]`: the length in whole seconds and the UTC day of the start. Your `Session` struct is enough; the formatting is a good exercise to try yourself. Timestamps can be before 1970 (negative).

### Hints
- Compare durations directly: `events[i] - events[i - 1] > idle`; chrono converts minutes to milliseconds for the comparison.
- To print the day yourself: `std::chrono::year_month_day{std::chrono::floor<std::chrono::days>(s.start)}`. `floor`, not `duration_cast`, for times before 1970.

### Starter
```cpp
#include <chrono>
#include <vector>

using Ms = std::chrono::sys_time<std::chrono::milliseconds>;
struct Session { Ms start; Ms end; };

std::vector<Session> solve(const std::vector<Ms>& events, std::chrono::minutes idle) {
    return {};
}
```

### Solution
```cpp
#include <chrono>
#include <vector>

using Ms = std::chrono::sys_time<std::chrono::milliseconds>;
struct Session { Ms start; Ms end; };

std::vector<Session> solve(const std::vector<Ms>& events, std::chrono::minutes idle) {
    std::vector<Session> out;
    for (Ms t : events) {
        if (out.empty() || t - out.back().end > idle) out.push_back({t, t});
        else out.back().end = t;
    }
    return out;
}
```

### Files
```python file=problem.py
import datetime
import random

from gymkit.spec import Problem


def reference(events_ms, idle_min):
    out = []
    for t in events_ms:
        if not out or t - out[-1][1] > idle_min * 60_000:
            out.append([t, t])
        else:
            out[-1][1] = t
    epoch = datetime.date(1970, 1, 1)
    return [[s, (e - s) // 1000, (epoch + datetime.timedelta(days=s // 86_400_000)).isoformat()] for s, e in out]


def rand_events(seed, n, start, spread):
    rng = random.Random(seed)
    t, ev = start, []
    for _ in range(n):
        t += rng.choice([0, rng.randrange(1, 60_000), rng.randrange(60_000, 3_600_000), spread])
        ev.append(t)
    return ev

CASES = [
        [[0, 60_000, 30 * 60_000 + 60_000, 30 * 60_000 + 60_001 + 30 * 60_000 + 1], 30],
        [[], 30],
        [[5], 1],
        [[1_700_000_000_000, 1_700_000_000_000, 1_700_000_060_000], 1],
        [[1_700_000_000_000, 1_700_000_060_001], 1],
        [[-1, 0, 1], 0],
        [[-86_400_001, -86_400_000, -1500], 30],
        [[-2_208_988_800_000, -2_208_988_800_000 + 59_999], 1],
        [[253_402_300_799_000], 5],
]


def cases():
    return [dict(zip(['events', 'idle'], c)) for c in CASES] + [
        {"events": rand_events(s, 100, st, 3 * 86_400_000), "idle": idle}
        for s, (st, idle) in enumerate([(1_700_000_000_000, 30), (-100_000_000_000, 15), (0, 60), (-1_000, 1)])]


def build():
    return Problem(slug='session_split', title='Split user activity into sessions', difficulty='easy',
                   summary='chrono, sys_time, floor, year_month_day, durations', params=['events', 'idle'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <cstdio>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto raw = gym::as<std::vector<long long>>(args[0]);
        auto idle = gym::as<long long>(args[1]);
        std::vector<Ms> events;
        for (long long t : raw) events.push_back(Ms{std::chrono::milliseconds{t}});
        return gym::timed([&] {
            namespace ch = std::chrono;
            std::vector<std::tuple<long long, long long, std::string>> out;
            for (const Session& s : solve(events, ch::minutes{idle})) {
                ch::year_month_day d{ch::floor<ch::days>(s.start)};
                char day[16];
                std::snprintf(day, sizeof day, "%04d-%02u-%02u", int(d.year()), unsigned(d.month()), unsigned(d.day()));
                out.emplace_back(s.start.time_since_epoch().count(),
                                 ch::floor<ch::seconds>(s.end - s.start).count(), day);
            }
            return out;
        });
    });
}
```

### Editorial
The loop is a one-pass scan, and chrono does the unit work: `t - out.back().end` is a `milliseconds` duration and comparing it with `minutes` converts exactly, so there is no `* 60000` to get wrong. Keeping `Ms` (milliseconds since 1970 in UTC) in the struct instead of a raw `long long` means a caller can't mix it up with seconds or with a steady-clock reading. The trap is in the reporting: an event at `-1500` ms is on 1969-12-31, and `duration_cast<days>` truncates toward zero to 1970-01-01. `floor<days>` gives the right day, the same rule as Python's `//`.

# 16 · Errors and exceptions
Throw, catch and unwind; or return the reason as a value.

## Exceptions and error handling
id: cpp_exceptions
minutes: 10
summary: throw, try and catch, the standard exception types, custom exceptions, stack unwinding, noexcept and exception safety.
concepts: exceptions, try, catch, throw, std::runtime_error, stack unwinding, noexcept, exception safety

```cpp
#include <cassert>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

class ParseError : public std::runtime_error {      // derive from a standard exception
public:
    ParseError(int line, const std::string& what)
        : std::runtime_error("line " + std::to_string(line) + ": " + what), line_(line) {}
    int line() const noexcept { return line_; }
private:
    int line_;
};

int parse_port(const std::string& s, int line) {
    int value = 0;
    try {
        std::size_t used = 0;
        value = std::stoi(s, &used);                 // throws invalid_argument or out_of_range
        if (used != s.size()) throw ParseError(line, "trailing characters in '" + s + "'");
    } catch (const std::invalid_argument&) {
        throw ParseError(line, "not a number: '" + s + "'");   // translate into our own error
    } catch (const std::out_of_range&) {
        throw ParseError(line, "number too large");
    }
    if (value < 1 || value > 65535) throw ParseError(line, "port out of range");
    return value;
}

struct Guard {                                       // a destructor runs during unwinding
    std::vector<std::string>& log;
    ~Guard() { log.push_back("released"); }
};

int main() {
    assert(parse_port("8080", 1) == 8080);

    std::vector<std::string> log;
    try {
        Guard g{log};
        parse_port("80x", 7);
        log.push_back("not reached");
    } catch (const ParseError& e) {                  // catch by const reference
        assert(e.line() == 7);
        log.push_back(e.what());
    }
    assert(log.size() == 2 && log[0] == "released" && log[1] == "line 7: trailing characters in '80x'");

    try {
        parse_port("99999999999", 2);
    } catch (const std::exception& e) {              // a base class catches every derived exception
        std::cout << e.what() << '\n';
    }

    std::vector<int> v;
    try { log.push_back(std::to_string(v.at(3))); } catch (const std::out_of_range&) { log.push_back("bad index"); }
    assert(log.back() == "bad index");
}
```

The program prints `line 2: number too large`.

`throw` leaves the current function and every caller until a matching `catch`. On the way, the destructors of all local objects run (**stack unwinding**), so RAII objects (`std::vector`, `std::unique_ptr`, `std::lock_guard`, the `Guard` above) release their resources even on the error path. Code that manages resources only with RAII is exception-safe without any `try` blocks.

**Throw by value, catch by `const&`.** Catching by value copies and slices a derived exception. Order `catch` clauses from most derived to most general. Derive your own errors from `std::runtime_error` (failures the program can't prevent: bad input, I/O) or `std::logic_error` (bugs), so a top-level `catch (const std::exception& e)` sees them all. If nothing catches an exception, the program calls `std::terminate`.

**`noexcept`** promises a function never throws; if it does anyway, the program terminates. Mark destructors (they are by default), move constructors and swap functions `noexcept`: containers rely on it (chapter 11).

**When to use what.** Exceptions suit errors that are rare and handled far from where they happen: a corrupt config at startup, a lost connection deep in a call stack. They cost nothing when not thrown, but a throw takes microseconds. For failures that are a normal outcome handled by the immediate caller (one malformed message in a stream), return `std::optional` or `std::expected` (later in this chapter). Some codebases (games, embedded, Google's style guide) build with exceptions disabled and use return values throughout.

## Parse a config file with exceptions
id: parse_config
difficulty: medium
minutes: 18
concepts: exceptions, custom exception types, std::map, string parsing

A service reads `key = value` settings at startup and must refuse to start on a bad file, saying exactly where the problem is. The exception type is given:

```cpp
struct ConfigError : std::runtime_error {
    using std::runtime_error::runtime_error;   // inherit the constructor taking a message
};
```

Write `std::map<std::string, std::string> parse_config(const std::string& text)`. Lines are separated by `\n` and numbered from 1:

- Blank lines (only spaces and tabs) and lines whose first non-blank character is `#` are skipped.
- Otherwise the line must contain `=`. The key is the text before the first `=`, the value the text after it, both with leading and trailing spaces and tabs removed. The value may be empty and may contain `=`.
- A key must be non-empty and consist only of `a`–`z`, `0`–`9`, `_` and `.`.

On the first bad line, throw `ConfigError` with the message `line N: ` followed by `expected key = value`, `bad key 'K'` (with the trimmed key) or `duplicate key 'K'`.

### Hints
- Write `std::string trim(const std::string& s)` with `find_first_not_of(" \t")` and `find_last_not_of(" \t")`; both return `npos` for an all-blank string.
- Split lines with `std::istringstream` and `std::getline(in, line)`, counting as you go.
- `throw ConfigError("line " + std::to_string(n) + ": bad key '" + key + "'");`

### Starter
```cpp
#include <map>
#include <stdexcept>
#include <string>

struct ConfigError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

std::map<std::string, std::string> parse_config(const std::string& text) {
    return {};
}
```

### Solution
```cpp
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>

struct ConfigError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

std::string trim(const std::string& s) {
    std::size_t b = s.find_first_not_of(" \t");
    if (b == std::string::npos) return "";
    std::size_t e = s.find_last_not_of(" \t");
    return s.substr(b, e - b + 1);
}

std::map<std::string, std::string> parse_config(const std::string& text) {
    std::map<std::string, std::string> out;
    std::istringstream in(text);
    int n = 0;
    for (std::string line; std::getline(in, line);) {
        ++n;
        std::string t = trim(line);
        if (t.empty() || t[0] == '#') continue;
        auto fail = [n](const std::string& why) { return ConfigError("line " + std::to_string(n) + ": " + why); };
        std::size_t eq = t.find('=');
        if (eq == std::string::npos) throw fail("expected key = value");
        std::string key = trim(t.substr(0, eq));
        bool ok = !key.empty();
        for (char c : key) ok = ok && ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '.');
        if (!ok) throw fail("bad key '" + key + "'");
        if (!out.emplace(key, trim(t.substr(eq + 1))).second) throw fail("duplicate key '" + key + "'");
    }
    return out;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(text):
    out = {}
    for n, line in enumerate(text.split("\n"), 1):
        t = line.strip(" \t")
        if not t or t[0] == "#":
            continue
        if "=" not in t:
            return ["error", f"line {n}: expected key = value"]
        key, _, value = t.partition("=")
        key = key.strip(" \t")
        if not key or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_." for c in key):
            return ["error", f"line {n}: bad key '{key}'"]
        if key in out:
            return ["error", f"line {n}: duplicate key '{key}'"]
        out[key] = value.strip(" \t")
    return ["ok", [[k, out[k]] for k in sorted(out)]]

CASES = [
        ["port = 8080\nhost=db.local\n# comment\n\n  log.level =  debug  \n"],
        ["a = 1\nb\n"],
        ["a = 1\n\t\nA = 2\n"],
        ["a = 1\nb = 2\na = 3\n"],
        ["url = http://x/?a=b\nempty =\n"],
        [""],
        ["   # indented comment\n= value\n"],
        ["db.pool_size = 10\nmy key = 1\n"],
        ["x=1\ny = 2 # not a comment\n"],
        ["x = 1\n\n\n\nbroken line\n"],
        ["k = v"],
        ["\t\t\n# only\n"],
]


def cases():
    return [dict(zip(['text'], c)) for c in CASES]


def build():
    return Problem(slug='parse_config', title='Parse a config file with exceptions', difficulty='medium',
                   summary='exceptions, custom exception types, std::map, string parsing', params=['text'],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        return gym::timed([&] {
            std::vector<std::pair<std::string, std::string>> items;
            try {
                auto m = parse_config(text);
                items.assign(m.begin(), m.end());
            } catch (const ConfigError& e) {
                return gym::Raw{"[\"error\"," + gym::dump(std::string(e.what())) + "]"};
            } catch (const std::exception& e) {
                return gym::Raw{"[\"not a ConfigError\"," + gym::dump(std::string(e.what())) + "]"};
            }
            return gym::Raw{"[\"ok\"," + gym::dump(items) + "]"};
        });
    });
}
```

### Editorial
The parser throws at the first bad line and lets the caller decide what to do; at startup that usually means logging `e.what()` and exiting with an error. Deriving `ConfigError` from `std::runtime_error` gives it a message and makes it catchable as `std::exception` by generic handlers, while code that cares can catch `ConfigError` specifically. The lambda `fail` builds the exception and `throw fail(...)` throws it, so every message has the same `line N: ` prefix. `map::emplace` returns whether it inserted, which detects duplicates without a second lookup. No cleanup code is needed on the error path: `out`, `in` and every string are destroyed during unwinding.

## All or nothing: the strong exception guarantee
id: cpp_strong_guarantee
minutes: 8
summary: What a function promises about its object when it throws, and three ways to change everything or nothing.
concepts: exception safety, strong guarantee, copy-and-swap, rollback, noexcept

```cpp
#include <cassert>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

class Playlist {
public:
    // Strong guarantee: do everything that can throw on a copy, then commit with a swap that can't.
    void add_all(const std::vector<std::string>& names) {
        std::vector<std::string> next = names_;
        for (const auto& name : names) {
            if (name.empty()) throw std::invalid_argument("empty name");
            next.push_back(name);
        }
        names_.swap(next);                           // noexcept: nothing can fail any more
    }
    std::size_t size() const { return names_.size(); }

private:
    std::vector<std::string> names_;
};

class Rollback {                                     // undoes a step unless told that all went well
public:
    explicit Rollback(int& value) : value_(value), old_(value) {}
    ~Rollback() { if (armed_) value_ = old_; }
    void commit() noexcept { armed_ = false; }

private:
    int& value_;
    int old_;
    bool armed_ = true;
};

int main() {
    Playlist p;
    p.add_all({"intro", "theme"});
    try {
        p.add_all({"outro", ""});                    // fails after "outro" was accepted
    } catch (const std::invalid_argument&) {}
    assert(p.size() == 2);                           // and the playlist never saw it

    int stock = 10;
    try {
        Rollback guard(stock);
        stock -= 3;
        throw std::runtime_error("payment failed");  // guard's destructor restores the stock
    } catch (const std::runtime_error&) {}
    std::cout << p.size() << ' ' << stock << '\n';
}
```

The program prints `2 10`.

When a member function throws, what state is the object in? There are four usual answers:

| Guarantee | After an exception |
|---|---|
| **no-throw** | it doesn't throw: destructors, `swap`, move operations |
| **strong** | nothing changed, as if the call had never happened |
| **basic** | the object is valid and leaks nothing, but its value may have changed |
| none | broken invariants or leaks: a bug |

RAII gives you the basic guarantee almost for free. The strong one takes a plan. Whatever the plan, the last step must be one that can't throw:

1. **Copy, change, swap.** The simplest. It costs a full copy per call, which is fine for a playlist and not for a table with a million rows.
2. **Validate first, then change.** No cost when the checks don't depend on earlier changes and the changes themselves can't fail.
3. **Undo log.** Change in place, remember how to reverse each step, and replay the log backwards on failure. The cost depends on the size of the change, not of the object. Databases do this.

Use a destructor (as in `Rollback`) or a `catch (...)` that ends in `throw;` to run the undo step. `throw;` rethrows the original exception with its type intact; `throw e;` would copy and slice it.

## Apply settings atomically
id: atomic_settings
difficulty: hard
minutes: 30
concepts: strong exception guarantee, undo log, rollback, std::map, exceptions

Operators push batches of changes to a running service. A batch is applied completely or not at all. Implement `class Settings`:

- `void apply(const std::vector<std::string>& batch)`: run the lines in order. `key=value` sets `key` (the first `=` separates them; the value may be empty). `-key` removes `key`.
- `const std::map<std::string, std::string>& values() const`: the current settings.

A line is invalid if it has no `=` and doesn't start with `-`, if its key is empty, or if it removes a key that doesn't exist **at that point** (an earlier line of the same batch may have set or removed it). A line starting with `-` is always a removal, even if it contains `=`. On the first invalid line throw `std::invalid_argument` with the message `line N: ` followed by the line, counting from 1. `values()` must then be exactly what it was before the call.

The service holds up to 20 000 settings and gets 20 000 small batches, many of them invalid, so copying all settings for each batch is too slow.

### Hints
- Before each change, remember the key and its old value as `std::optional<std::string>`: empty means the key wasn't there.
- On failure go through the log **backwards**: the same key may have changed twice.
- `catch (...) { roll back; throw; }` around the loop also covers `std::bad_alloc`.

### Starter
```cpp
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

class Settings {
public:
    void apply(const std::vector<std::string>& batch) {}
    const std::map<std::string, std::string>& values() const { return values_; }

private:
    std::map<std::string, std::string> values_;
};
```

### Solution
```cpp
#include <map>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

class Settings {
public:
    void apply(const std::vector<std::string>& batch) {
        std::vector<std::pair<std::string, std::optional<std::string>>> undo;   // key, value before the change
        try {
            for (std::size_t i = 0; i < batch.size(); ++i) {
                const std::string& line = batch[i];
                auto fail = [&] { return std::invalid_argument("line " + std::to_string(i + 1) + ": " + line); };
                const bool removing = !line.empty() && line[0] == '-';
                const std::size_t eq = line.find('=');
                if (!removing && eq == std::string::npos) throw fail();
                std::string key = removing ? line.substr(1) : line.substr(0, eq);
                if (key.empty()) throw fail();
                auto it = values_.find(key);
                if (removing && it == values_.end()) throw fail();
                // Log first: if this throws, nothing has changed yet.
                undo.emplace_back(key, it == values_.end() ? std::nullopt : std::optional(it->second));
                if (removing) values_.erase(it);
                else values_[key] = line.substr(eq + 1);
            }
        } catch (...) {
            for (auto step = undo.rbegin(); step != undo.rend(); ++step) {
                if (step->second) values_[step->first] = std::move(*step->second);
                else values_.erase(step->first);
            }
            throw;
        }
    }
    const std::map<std::string, std::string>& values() const { return values_; }

private:
    std::map<std::string, std::string> values_;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(batches):
    values, results = {}, []
    for batch in batches:
        undo, error = [], "ok"
        for n, line in enumerate(batch, 1):
            removing = line.startswith("-")
            key = line[1:] if removing else line.partition("=")[0]
            if (not removing and "=" not in line) or not key or (removing and key not in values):
                error = f"line {n}: {line}"
                for k, old in reversed(undo):
                    if old is None:
                        values.pop(k, None)
                    else:
                        values[k] = old
                break
            undo.append((key, values.get(key)))
            if removing:
                del values[key]
            else:
                values[key] = line.partition("=")[2]
        results.append(error)
    return [results, [[k, values[k]] for k in sorted(values)]]


CASES = [
    [["port=80", "host=a"], ["port=81", "oops"], ["-host"]],
    [["a=1"], ["a=2", "a=3", "-a", "-a"]],
    [["a=1"], ["-a", "a=5", "b=1", "=x"]],
    [["x="], ["x=a=b"], ["-x=a"], ["-"], [""]],
    [["-ghost"], ["t=1", "-t"], []],
    [["k=1", "k=2", "-k", "k=3"], ["k=4", "-k", "bad"]],
]


def large():
    rng = random.Random(8)
    batches = [[f"key.{i:05d}={i}" for i in range(20_000)]]
    for i in range(20_000):
        k = rng.randrange(20_000)
        batches.append([f"key.{k:05d}=v{i}", f"new.{i % 50}={i}"] + (["broken"] if rng.random() < 0.7 else []))
    return batches


def cases():
    return [{"batches": b} for b in CASES] + [{"batches": large(), "_name": "20 000 batches on 20 000 settings"}]


def big(seed=0):
    return {"batches": large()}


def build():
    return Problem(slug="atomic_settings", title="Apply settings atomically", difficulty="hard",
                   summary="strong exception guarantee, undo log, rollback, std::map, exceptions",
                   params=["batches"], reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto batches = gym::as<std::vector<std::vector<std::string>>>(args[0]);
        return gym::timed([&] {
            Settings settings;
            std::vector<std::string> results;
            for (const auto& batch : batches) {
                try {
                    settings.apply(batch);
                    results.push_back("ok");
                } catch (const std::invalid_argument& e) {
                    results.push_back(e.what());
                }
            }
            std::vector<std::pair<std::string, std::string>> values(settings.values().begin(), settings.values().end());
            return gym::Raw{"[" + gym::dump(results) + "," + gym::dump(values) + "]"};
        });
    });
}
```

### Editorial
Copy-and-swap is the first thing to try, and correct: `auto next = values_; ...; values_.swap(next);`. It copies 20 000 settings for every batch of two lines, 4 × 10⁸ nodes in the big case. The undo log makes the cost proportional to the batch.

Order matters twice. Each step is **logged before** it is applied, so an exception between the two leaves nothing unrecorded. And the log is replayed **backwards**: in `a=2, a=3` the first entry holds the original value, so it must be restored last.

Checking all lines first and then applying them also works, but the check needs the state after the earlier lines (`t=1` then `-t` is valid), so it has to keep an overlay of pending changes. One weakness remains here: `values_[key] = ...` in the rollback can allocate, and so throw, when a removed key is put back. Keeping the removed node with `values_.extract(it)` and reinserting it closes that gap, because node insertion doesn't allocate.

## Return typed errors with C++23
id: cpp23_expected
minutes: 7
summary: Use expected when the caller needs the reason for a failure.
concepts: C++23, expected, error handling

`std::optional<int>` says a value is missing, not why. A caller that should reconnect on `offline` and reject on `invalid` needs the reason. C++23's `std::expected<T, E>` holds a `T` or an error `E`, with no exception and no allocation.

**Local experiment** · Save as `decode.cpp` and run `c++ -std=c++23 decode.cpp -o decode && ./decode` on a toolchain whose library has `<expected>` (GCC 12+, Clang 16+ with libc++ 16+). The assertions are silent on success.

```cpp
#include <cassert>
#include <expected>

enum class Fault { offline, invalid };

std::expected<int, Fault> decode(bool online, int raw) {
    if (!online) return std::unexpected(Fault::offline);
    if (raw < -100 || raw > 100) return std::unexpected(Fault::invalid);
    return raw;
}

int main() {
    auto good = decode(true, 0);
    assert(good && *good == 0);
    auto bad = decode(true, 101);
    assert(!bad && bad.error() == Fault::invalid);
#if __cpp_lib_expected >= 202211L  // transform and and_then: GCC 13+, not GCC 12
    auto shifted = decode(true, 5).transform([](int x) { return x + 2; });
    assert(shifted && *shifted == 7);
#endif
}
```

Check before you dereference: `*bad` on an error is undefined, and `error()` on a value is undefined too. `transform` maps a success and passes an error through; `and_then` chains another step that can fail. Both arrived after the first `<expected>` (library version 202211L), so GCC 12 has `expected` without them.

Exceptions or `expected`? Use exceptions for failures that unwind far (a corrupt config at startup). Use `expected` when failure is a normal outcome the immediate caller handles, such as one malformed message out of millions, where a throw per message costs microseconds.

# 17 · Project · A key-value store
Build a small database in three steps: parse commands, decode a log that may be damaged, and keep the data in a file that survives crashes.

## Turn a command line into a typed value
id: cpp_scanner
minutes: 8
summary: Scan text with one position that only moves forward, and return either a typed command or an error.
concepts: scanners, std::variant, string_view, error values, parsing

This project is a store you could put behind a socket: `set`, `get` and `erase` on string keys, kept in a file. This chapter builds its three parts. First, the text the user types becomes a typed command.

```cpp
#include <cctype>
#include <charconv>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <variant>

class Scanner {
public:
    explicit Scanner(std::string_view text) : text_(text) {}

    bool take(char c) {                              // consume c if it is next
        skip_spaces();
        if (at_ == text_.size() || text_[at_] != c) return false;
        ++at_;
        return true;
    }
    std::optional<std::string_view> name() {
        skip_spaces();
        const std::size_t start = at_;
        while (at_ < text_.size() && std::isalpha(static_cast<unsigned char>(text_[at_]))) ++at_;
        if (at_ == start) return std::nullopt;
        return text_.substr(start, at_ - start);
    }
    std::optional<int> number() {
        skip_spaces();
        int value = 0;
        auto [end, error] = std::from_chars(text_.data() + at_, text_.data() + text_.size(), value);
        if (error != std::errc{}) return std::nullopt;
        at_ = static_cast<std::size_t>(end - text_.data());
        return value;
    }
    bool done() { skip_spaces(); return at_ == text_.size(); }

private:
    void skip_spaces() { while (at_ < text_.size() && text_[at_] == ' ') ++at_; }
    std::string_view text_;
    std::size_t at_ = 0;                             // everything before it has been understood
};

struct Assign { std::string name; int value; };
struct Print { std::string name; };
struct Bad { std::string reason; };
using Statement = std::variant<Assign, Print, Bad>;

Statement parse(std::string_view line) {             // name = number   or   name ?
    Scanner in(line);
    auto name = in.name();
    if (!name) return Bad{"expected a name"};
    if (in.take('?')) return in.done() ? Statement(Print{std::string(*name)}) : Bad{"text after ?"};
    if (!in.take('=')) return Bad{"expected = or ?"};
    auto value = in.number();
    if (!value) return Bad{"expected a number"};
    if (!in.done()) return Bad{"text after the number"};
    return Assign{std::string(*name), *value};
}

int main() {
    std::cout << std::get<Assign>(parse("  retries = 5")).value << ", "
              << std::get<Print>(parse("retries ?")).name << ", "
              << std::get<Bad>(parse("retries = 5x")).reason << '\n';
}
```

The program prints `5, retries, text after the number`.

A **scanner** holds the text and one position. Each function reads one kind of thing: it either consumes it and moves the position, or leaves the position alone and says no. The grammar in `parse` then reads from top to bottom, one line per rule.

**Splitting on spaces first doesn't work** once values may be quoted: in `set note "two words"` the space inside the quotes is data. What a character means depends on where you are, and the position in the code (inside or outside the quoted loop) is that state.

**The result is a variant.** Code that runs commands calls `std::visit` and gets a compile error when someone adds a statement and forgets a case. An error is an ordinary alternative, since typing errors are expected.

Three habits avoid most parser bugs: compare the position with the size before every read; decide what each function leaves unread; and check at the end that nothing is left over, or `5x` passes as 5.

## Parse the store's commands
id: kv_parse
difficulty: medium
minutes: 25
concepts: scanners, escapes, std::variant, error handling, parsing

Write `Command parse_command(std::string_view line)` for the store's three commands: `set <key> <value>`, `get <key>` and `erase <key>`.

**Words** are separated by one or more spaces, and spaces at both ends are ignored.

- A **bare word** is a run of characters other than spaces and `"`.
- A **quoted word** starts and ends with `"` and may contain spaces or be empty. Inside it `\"`, `\\` and `\n` stand for a quote, a backslash and a newline. A backslash in a bare word is an ordinary character.

**Errors.** Read all words from left to right and return `Invalid` with the first problem you meet:

| Reason | When |
|---|---|
| `bad quote` | a `"` inside or right after a bare word, or anything but a space right after a closing `"` |
| `bad escape` | inside quotes, a backslash followed by any other character |
| `unterminated quote` | the line ends inside quotes, also right after a backslash |

If all words are fine, check the command in this order: `empty line` (no words), `unknown command`, `wrong number of arguments`, `empty key`. The command name is lower case, and an empty value is allowed.

### Hints
- Write `next_word` as a member of a small scanner, or as a loop in one function that fills a `std::vector<std::string>`.
- After a closing quote and after a bare word the rule is the same: the next character must be a space or the end.
- Inside quotes, test for the end of the line in two places: before reading a character, and after a backslash.

### Starter
```cpp
#include <string>
#include <string_view>
#include <variant>

struct Set { std::string key, value; };
struct Get { std::string key; };
struct Erase { std::string key; };
struct Invalid { std::string reason; };
using Command = std::variant<Set, Get, Erase, Invalid>;

Command parse_command(std::string_view line) {
    return Invalid{"not written yet"};
}
```

### Solution
```cpp
#include <string>
#include <string_view>
#include <utility>
#include <variant>
#include <vector>

struct Set { std::string key, value; };
struct Get { std::string key; };
struct Erase { std::string key; };
struct Invalid { std::string reason; };
using Command = std::variant<Set, Get, Erase, Invalid>;

Command parse_command(std::string_view line) {
    std::vector<std::string> words;
    std::size_t at = 0;
    while (true) {
        while (at < line.size() && line[at] == ' ') ++at;
        if (at == line.size()) break;
        std::string& word = words.emplace_back();
        if (line[at] == '"') {
            ++at;
            while (true) {
                if (at == line.size()) return Invalid{"unterminated quote"};
                char c = line[at++];
                if (c == '"') break;
                if (c == '\\') {
                    if (at == line.size()) return Invalid{"unterminated quote"};
                    c = line[at++];
                    if (c == 'n') c = '\n';
                    else if (c != '"' && c != '\\') return Invalid{"bad escape"};
                }
                word += c;
            }
        } else {
            while (at < line.size() && line[at] != ' ' && line[at] != '"') word += line[at++];
        }
        if (at < line.size() && line[at] != ' ') return Invalid{"bad quote"};
    }

    if (words.empty()) return Invalid{"empty line"};
    const std::string& name = words[0];
    if (name != "set" && name != "get" && name != "erase") return Invalid{"unknown command"};
    if (words.size() != (name == "set" ? 3u : 2u)) return Invalid{"wrong number of arguments"};
    if (words[1].empty()) return Invalid{"empty key"};
    if (name == "set") return Set{std::move(words[1]), std::move(words[2])};
    if (name == "get") return Get{std::move(words[1])};
    return Erase{std::move(words[1])};
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

ESCAPES = {"n": "\n", '"': '"', "\\": "\\"}


def reference(line):
    words, i, n = [], 0, len(line)
    while True:
        while i < n and line[i] == " ":
            i += 1
        if i == n:
            break
        word = ""
        if line[i] == '"':
            i += 1
            while True:
                if i >= n:
                    return ["invalid", "unterminated quote"]
                if line[i] == '"':
                    i += 1
                    break
                if line[i] == "\\":
                    if i + 1 >= n:
                        return ["invalid", "unterminated quote"]
                    if line[i + 1] not in ESCAPES:
                        return ["invalid", "bad escape"]
                    word += ESCAPES[line[i + 1]]
                    i += 2
                else:
                    word += line[i]
                    i += 1
        else:
            while i < n and line[i] not in ' "':
                word += line[i]
                i += 1
        if i < n and line[i] != " ":
            return ["invalid", "bad quote"]
        words.append(word)
    if not words:
        return ["invalid", "empty line"]
    counts = {"set": 3, "get": 2, "erase": 2}
    if words[0] not in counts:
        return ["invalid", "unknown command"]
    if len(words) != counts[words[0]]:
        return ["invalid", "wrong number of arguments"]
    if not words[1]:
        return ["invalid", "empty key"]
    return words


CASES = [
    "set color blue",
    "get color",
    "  erase   color  ",
    'set note "two words"',
    r'set note "say \"hi\" to C:\\ and\nleave"',
    r"set path C:\new",
    'set color ""',
    'get ""',
    "",
    "    ",
    "GET color",
    "drop table",
    "set color",
    "set color dark blue",
    "get",
    'set note "never closed',
    'set note "ends in a backslash\\',
    r'set note "a\tb"',
    'set no"te x',
    'set "a"b x',
    'set "a""b"',
    '"get" color',
    'wrong "never closed',
    r'set "\q" "open',
    'get "a b"  ',
    '"',
]


def cases():
    return [{"line": line} for line in CASES]


def build():
    return Problem(slug="kv_parse", title="Parse the store's commands", difficulty="medium",
                   summary="scanners, escapes, std::variant, error handling, parsing", params=["line"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

struct Fields {
    std::vector<std::string> operator()(const Set& c) const { return {"set", c.key, c.value}; }
    std::vector<std::string> operator()(const Get& c) const { return {"get", c.key}; }
    std::vector<std::string> operator()(const Erase& c) const { return {"erase", c.key}; }
    std::vector<std::string> operator()(const Invalid& c) const { return {"invalid", c.reason}; }
};

int main() {
    return gym::serve([](const gym::Json& args) {
        auto line = gym::as<std::string>(args[0]);
        return gym::timed([&] { return std::visit(Fields{}, parse_command(std::string_view(line))); });
    });
}
```

### Editorial
The work splits into two layers that don't know about each other. The first turns characters into words and is the only place that knows about quotes. The second looks at finished words, where a quoted `"get"` and a bare `get` are the same thing. Mixing them, for example by searching for `set ` with `find` and handling quotes only in the value, is where the edge cases multiply.

Both kinds of word end with the same check: the next character must be a space or the end. That one line rejects `no"te`, `"a"b` and `"a""b"`.

A word is built in a `std::string`, not cut out as a `string_view`, because escapes make the text differ from the input. The error is returned as a value with a reason, so the caller can show it, and no half-filled command ever leaves the function.

## Records in a binary log
id: cpp_binary_log
minutes: 9
summary: Write integers in a fixed byte order, frame records with lengths, and detect damage with a checksum.
concepts: binary formats, little endian, framing, checksums, torn writes

The store's file is a **log**: every change is appended as a record, and reading the log from the start rebuilds the data. Appending never touches old bytes, so a crash can only damage the end.

```cpp
#include <cstdint>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>

void put_u32(std::string& out, std::uint32_t x) {    // least significant byte first, on every machine
    for (int shift = 0; shift < 32; shift += 8) out += static_cast<char>(x >> shift);
}
std::uint32_t get_u32(std::string_view in) {
    std::uint32_t x = 0;
    for (int i = 0; i < 4; ++i) x |= std::uint32_t{static_cast<unsigned char>(in[i])} << (8 * i);
    return x;
}
std::uint32_t checksum(std::string_view bytes) {     // FNV-1a
    std::uint32_t h = 2166136261u;
    for (unsigned char c : bytes) h = (h ^ c) * 16777619u;
    return h;
}

std::string frame(std::string_view text) {           // [checksum][length][text]
    std::string body;
    put_u32(body, static_cast<std::uint32_t>(text.size()));
    body += text;
    std::string out;
    put_u32(out, checksum(body));                    // covers the length too
    return out + body;
}

std::optional<std::string_view> unframe(std::string_view in) {
    if (in.size() < 8) return std::nullopt;          // the header is cut off
    const std::uint32_t length = get_u32(in.substr(4));
    if (length > in.size() - 8) return std::nullopt; // the text is cut off, or the length is garbage
    if (checksum(in.substr(4, 4 + std::size_t{length})) != get_u32(in)) return std::nullopt;
    return in.substr(8, length);
}

int main() {
    std::string record = frame("color=blue");
    std::string torn = record.substr(0, record.size() - 3);
    std::string flipped = record;
    flipped[10] ^= 1;                                // one bit
    std::cout << *unframe(record) << ' ' << record.size() << ' '
              << unframe(torn).has_value() << unframe(flipped).has_value() << '\n';
}
```

The program prints `color=blue 18 00`.

**Why lengths?** Values may contain any byte, so no separator is safe. With the length first, the reader knows how much to take and can jump to the next record.

**Byte order.** Writing the `std::uint32_t` with `memcpy` stores it in the machine's order, and a struct also brings padding. Shifts define the order in the file, whatever machine reads it. Convert each byte through `unsigned char`: a plain `char` may be negative, and the sign bits would spill into the rest.

**Torn writes.** When the power fails in the middle of an append, the file ends with part of a record, or with the right length and unwritten bytes in it. The length check finds the first kind, the checksum the second. FNV-1a is short and good at catching accidents; storage systems use CRC-32C, which has hardware support. Neither stops someone who changes the file on purpose.

**Never trust a length you read.** `std::string text(length, '\0')` with a damaged length asks for up to 4 GB before anything has been checked. Compare with the bytes that are really there, and write it so that it can't overflow: `length > in.size() - 8` after checking `in.size() >= 8`, not `length + 8 > in.size()`, which wraps when both sides are 32 bits wide.

## Rebuild the data from a damaged log
id: kv_replay
difficulty: hard
minutes: 25
concepts: binary parsing, framing, checksums, overflow, crash recovery

After a crash, the store reads its log. Every record is laid out like this, all integers 32-bit little endian:

| Bytes | Content |
|---|---|
| 4 | checksum: FNV-1a of everything after it in this record |
| 4 | key length |
| 4 | value length, or `0xFFFFFFFF` for an erase record, which has no value |
| … | key, then value |

Write `Replay replay(std::string_view log)`:

- Apply the records in order: a set record adds or replaces the key, an erase record removes it if it is there.
- Stop at the first record that is cut off or whose checksum is wrong. Nothing after it can be trusted.
- Return the data and `valid`, the number of bytes up to the end of the last good record. The store will cut the file there.

`get_u32` and `checksum` are given. Lengths in a damaged record can be anything, and keys and values can contain any byte.

### Hints
- Keep a `std::size_t at` and work on `log.substr(at)`, which copies nothing.
- Check that 12 bytes are left, then the lengths against what is left after the header, then the checksum. Only then create strings.
- Two 32-bit lengths can add up to more than 32 bits. Convert to `std::uint64_t` before adding.

### Starter
```cpp
#include <cstddef>
#include <cstdint>
#include <map>
#include <string>
#include <string_view>

struct Replay {
    std::map<std::string, std::string> data;
    std::size_t valid = 0;
};

inline std::uint32_t get_u32(std::string_view in) {
    std::uint32_t x = 0;
    for (int i = 0; i < 4; ++i) x |= std::uint32_t{static_cast<unsigned char>(in[i])} << (8 * i);
    return x;
}
inline std::uint32_t checksum(std::string_view bytes) {
    std::uint32_t h = 2166136261u;
    for (unsigned char c : bytes) h = (h ^ c) * 16777619u;
    return h;
}

Replay replay(std::string_view log) {
    return {};
}
```

### Solution
```cpp
#include <cstddef>
#include <cstdint>
#include <map>
#include <string>
#include <string_view>

struct Replay {
    std::map<std::string, std::string> data;
    std::size_t valid = 0;
};

inline std::uint32_t get_u32(std::string_view in) {
    std::uint32_t x = 0;
    for (int i = 0; i < 4; ++i) x |= std::uint32_t{static_cast<unsigned char>(in[i])} << (8 * i);
    return x;
}
inline std::uint32_t checksum(std::string_view bytes) {
    std::uint32_t h = 2166136261u;
    for (unsigned char c : bytes) h = (h ^ c) * 16777619u;
    return h;
}

Replay replay(std::string_view log) {
    constexpr std::uint32_t kErase = 0xFFFFFFFF;
    constexpr std::size_t kHeader = 12;
    Replay out;
    while (true) {
        const std::string_view rest = log.substr(out.valid);
        if (rest.size() < kHeader) return out;
        const std::uint32_t key_size = get_u32(rest.substr(4)), value_size = get_u32(rest.substr(8));
        const bool erase = value_size == kErase;
        const std::uint64_t body = std::uint64_t{key_size} + (erase ? 0 : value_size);
        if (body > rest.size() - kHeader) return out;
        const std::size_t size = kHeader + static_cast<std::size_t>(body);
        if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) return out;

        std::string key(rest.substr(kHeader, key_size));
        if (erase) out.data.erase(key);
        else out.data.insert_or_assign(std::move(key), std::string(rest.substr(kHeader + key_size, value_size)));
        out.valid += size;
    }
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def fnv(data):
    h = 2166136261
    for b in data:
        h = (h ^ b) * 16777619 & 0xFFFFFFFF
    return h


def framed(key_size, value_size, body):
    rest = key_size.to_bytes(4, "little") + value_size.to_bytes(4, "little") + body
    return fnv(rest).to_bytes(4, "little") + rest


def put(key, value):
    return framed(len(key), len(value), key + value)


def drop(key):
    return framed(len(key), 0xFFFFFFFF, key)


def reference(log):
    data, at, log = {}, 0, bytes.fromhex(log)
    while len(log) - at >= 12:
        key_size, value_size = (int.from_bytes(log[at + i:at + i + 4], "little") for i in (4, 8))
        erase = value_size == 0xFFFFFFFF
        end = at + 12 + key_size + (0 if erase else value_size)
        if end > len(log) or fnv(log[at + 4:end]) != int.from_bytes(log[at:at + 4], "little"):
            break
        key = log[at + 12:at + 12 + key_size]
        if erase:
            data.pop(key, None)
        else:
            data[key] = log[at + 12 + key_size:end]
        at = end
    return {"data": [[k.hex(), data[k].hex()] for k in sorted(data)], "valid": at}


def cases():
    a, b, c = put(b"color", b"blue"), put(b"size", b"10"), put(b"color", b"red")
    flipped = bytearray(b)
    flipped[-1] ^= 1
    length = bytearray(b)
    length[7] = 0x7F                                  # a key length of 2 GB
    rng = random.Random(5)
    many = b"".join(
        drop(b"k%d" % rng.randrange(300)) if rng.random() < 0.2 else put(b"k%d" % rng.randrange(300), rng.randbytes(rng.randrange(40)))
        for _ in range(20_000))
    logs = [
        ("two keys", a + b),
        ("a later set replaces the value", a + b + c),
        ("an erase record", a + b + drop(b"color")),
        ("erasing a missing key", a + drop(b"nope") + b),
        ("an empty log", b""),
        ("empty key and empty value", put(b"", b"x") + put(b"y", b"")),
        ("binary keys and values", put(b"\x00\xff\n", b"\x80\x00\x81") + put(b"\x00", b"\xff" * 200)),
        ("the header is cut off", a + b[:7]),
        ("the value is cut off", a + b[:-1]),
        ("a flipped bit in the middle", a + bytes(flipped) + c),
        ("a wrong checksum in the first record", b"\0" + a[1:] + b),
        ("a damaged length", a + bytes(length) + c),
        ("lengths that add up to 16 in 32 bits", a + framed(0xFFFFFFF0, 0x20, b"x" * 16) + c),
        ("a length just past the end", a + framed(4, 13, b"size" + b"10" * 6)),
        ("zeros at the end", a + b + bytes(64)),
        ("20 000 records", many + b[:-1]),
    ]
    return [{"log": log.hex(), "_name": name} for name, log in logs]


def build():
    return Problem(slug="kv_replay", title="Rebuild the data from a damaged log", difficulty="hard",
                   summary="binary parsing, framing, checksums, overflow, crash recovery", params=["log"],
                   reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <memory>
#include "gym_io.hpp"
#include "solution.cpp"

std::string from_hex(const std::string& hex) {
    std::string out(hex.size() / 2, '\0');
    for (std::size_t i = 0; i < out.size(); ++i) out[i] = static_cast<char>(std::stoi(hex.substr(2 * i, 2), nullptr, 16));
    return out;
}
std::string to_hex(const std::string& bytes) {
    std::string out;
    for (unsigned char c : bytes) (out += "0123456789abcdef"[c >> 4]) += "0123456789abcdef"[c & 15];
    return out;
}

int main() {
    return gym::serve([](const gym::Json& args) {
        const std::string log = from_hex(gym::as<std::string>(args[0]));
        std::unique_ptr<char[]> exact(new char[log.size()]);       // so AddressSanitizer sees any read past the end
        std::copy(log.begin(), log.end(), exact.get());
        Replay out;
        auto result = gym::timed([&] {
            out = replay(std::string_view(exact.get(), log.size()));
            return 0;
        });
        std::vector<std::pair<std::string, std::string>> data;
        for (const auto& [key, value] : out.data) data.emplace_back(to_hex(key), to_hex(value));
        result.json = "{\"data\":" + gym::dump(data) + ",\"valid\":" + gym::dump(out.valid) + "}";
        return result;
    });
}
```

### Editorial
The checks come in the order in which they make the next one safe: enough bytes for the header, then enough bytes for the lengths it claims, then the checksum over exactly those bytes. Only after the third does the code believe anything it read and allocate memory.

The overflow case is worth a second look. With `std::uint32_t` arithmetic, the lengths `0xFFFFFFF0` and `0x20` add up to `0x10`, the size check passes, and the checksum of those 16 bytes is even correct. The next step then uses a key length of 4 GB. Attackers build such inputs deliberately, and widening one operand before the addition is the whole fix.

A run of zeros at the end is common after a crash, because file systems may extend a file before its data is written. A record of twelve zero bytes has plausible lengths of 0 and 0, and is rejected only because the FNV-1a hash of zeros isn't 0. A checksum that maps zeros to zero, such as a plain sum, would accept it as an empty key.

Why stop at the first bad record instead of searching for the next good one? Later records may depend on the lost one, such as an erase after it, and data that merely looks like a record inside a value could be picked up.

## Keep a file correct through a crash
id: cpp_durable_files
minutes: 8
summary: Append and flush, cut off a damaged tail, and replace a whole file with a temporary file and rename.
concepts: append mode, flush, fsync, resize_file, atomic rename

```cpp
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>

namespace fs = std::filesystem;

std::string read_all(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), {}};
}

void replace_file(const fs::path& path, const std::string& content) {
    fs::path tmp = path;
    tmp += ".tmp";                                   // same folder, so the rename stays on one file system
    std::ofstream out(tmp, std::ios::binary | std::ios::trunc);
    out << content;
    out.close();                                     // flushes, and sets the state if that fails
    if (!out) throw std::runtime_error("cannot write " + tmp.string());
    fs::rename(tmp, path);                           // readers see the old file or the new one
}

int main() {
    const fs::path path = fs::temp_directory_path() / "cpp-course-durable.log";
    std::ofstream(path, std::ios::binary) << "one;two;thr";   // a crash cut the last record

    fs::resize_file(path, 8);                        // keep the good part
    std::ofstream log(path, std::ios::binary | std::ios::app);
    log << "three;" << std::flush;                   // in the file now, not only in our buffer
    assert(read_all(path) == "one;two;three;");
    log.close();

    replace_file(path, "three;");
    std::cout << read_all(path) << ' ' << fs::file_size(path) << '\n';
    fs::remove(path);
}
```

The program prints `three; 6`.

**Append and flush.** `std::ios::app` writes at the end of the file every time. An `ofstream` collects small writes in a buffer inside your process, so a crash of the program loses them. `std::flush` hands them to the operating system, after which they survive a crash of the program.

**Power loss is a different failure.** The operating system also keeps written data in memory for a while. To force it to the disk you call `fsync(fd)` (POSIX) or `FlushFileBuffers` (Windows). The standard library has no portable way to do it. An `fsync` takes from about 0.1 ms on a fast SSD to 10 ms on a hard disk, so databases share one among many commits.

**Cut before you append.** Records written after a damaged tail would be unreachable, because replay stops at the damage. So a store first cuts the file with `resize_file`.

**Compaction.** A log grows with every change, even if the same key is set over and over. From time to time the store writes a fresh log with only the live data. Doing that in place is dangerous: a crash halfway leaves neither the old data nor the new. Write a temporary file next to the original and `rename` it. On POSIX systems a rename replaces the target in one step. A leftover `.tmp` file from a crash was never part of the store and is simply overwritten.

After the rename, a stream that was already open still refers to the **old** file, which now has no name. Reopen the log, or everything you append is lost.

## A store that survives crashes
id: kv_store
difficulty: hard
minutes: 40
concepts: log-structured storage, crash recovery, compaction, atomic rename, amortized cost

Put the parts together. `encode` and `replay` are given (the record format and the function from the previous lab). Write `class Store`:

- `explicit Store(std::filesystem::path path)`: open the store, or start an empty one if the file doesn't exist. Recover from a damaged tail: keep the good records and cut off the rest.
- `void set(const std::string& key, const std::string& value)`
- `bool erase(const std::string& key)`: returns whether the key was there. Erasing a missing key writes nothing.
- `std::optional<std::string> get(const std::string& key) const`
- `std::size_t size() const`: the number of keys.

**Durability.** When `set` or `erase` returns, the change is in the file. The grader kills stores without running their destructor and opens the file again.

**Compaction.** The file must stay small: after every operation it is at most 4096 bytes plus three times the size of the records needed for the live data alone. Rewrite it through `path` + `.tmp` and a rename. A `.tmp` file left by an earlier crash must be ignored, and none may remain after an operation returns.

One case makes 60 000 changes to a store with thousands of keys, so an operation can't rewrite the file each time or add up the sizes of all records.

### Hints
- Members: the path, the `std::map`, a `std::ofstream` in append mode, the bytes in the file and the bytes of the live records. A record's size is `12 + key.size() + value.size()`.
- Update both sizes on every change. A replaced or erased value makes its old record garbage, and an erase record is garbage from the start.
- Compact when the file is larger than 4096 bytes plus twice the live size. Each rewrite is then paid for by the garbage written since the last one.
- After the rename, close and reopen the append stream.

### Starter
```cpp
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <map>
#include <optional>
#include <string>
#include <string_view>

inline void put_u32(std::string& out, std::uint32_t x) {
    for (int shift = 0; shift < 32; shift += 8) out += static_cast<char>(x >> shift);
}
inline std::uint32_t get_u32(std::string_view in) {
    std::uint32_t x = 0;
    for (int i = 0; i < 4; ++i) x |= std::uint32_t{static_cast<unsigned char>(in[i])} << (8 * i);
    return x;
}
inline std::uint32_t checksum(std::string_view bytes) {
    std::uint32_t h = 2166136261u;
    for (unsigned char c : bytes) h = (h ^ c) * 16777619u;
    return h;
}
constexpr std::uint32_t kErase = 0xFFFFFFFF;

// A set record, or an erase record when value is nullopt.
inline std::string encode(const std::string& key, const std::optional<std::string>& value) {
    std::string body, out;
    put_u32(body, static_cast<std::uint32_t>(key.size()));
    put_u32(body, value ? static_cast<std::uint32_t>(value->size()) : kErase);
    body += key;
    if (value) body += *value;
    put_u32(out, checksum(body));
    return out + body;
}

struct Replay {
    std::map<std::string, std::string> data;
    std::size_t valid = 0;                           // bytes up to the end of the last good record
};
inline Replay replay(std::string_view log) {
    Replay out;
    while (true) {
        const std::string_view rest = log.substr(out.valid);
        if (rest.size() < 12) return out;
        const std::uint32_t key_size = get_u32(rest.substr(4)), value_size = get_u32(rest.substr(8));
        const std::uint64_t body = std::uint64_t{key_size} + (value_size == kErase ? 0 : value_size);
        if (body > rest.size() - 12) return out;
        const std::size_t size = 12 + static_cast<std::size_t>(body);
        if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) return out;
        std::string key(rest.substr(12, key_size));
        if (value_size == kErase) out.data.erase(key);
        else out.data.insert_or_assign(std::move(key), std::string(rest.substr(12 + key_size, value_size)));
        out.valid += size;
    }
}

class Store {
public:
    explicit Store(std::filesystem::path path) {}

    void set(const std::string& key, const std::string& value) {}
    bool erase(const std::string& key) { return false; }
    std::optional<std::string> get(const std::string& key) const { return std::nullopt; }
    std::size_t size() const { return 0; }
};
```

### Solution
```cpp
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>

inline void put_u32(std::string& out, std::uint32_t x) {
    for (int shift = 0; shift < 32; shift += 8) out += static_cast<char>(x >> shift);
}
inline std::uint32_t get_u32(std::string_view in) {
    std::uint32_t x = 0;
    for (int i = 0; i < 4; ++i) x |= std::uint32_t{static_cast<unsigned char>(in[i])} << (8 * i);
    return x;
}
inline std::uint32_t checksum(std::string_view bytes) {
    std::uint32_t h = 2166136261u;
    for (unsigned char c : bytes) h = (h ^ c) * 16777619u;
    return h;
}
constexpr std::uint32_t kErase = 0xFFFFFFFF;

// A set record, or an erase record when value is nullopt.
inline std::string encode(const std::string& key, const std::optional<std::string>& value) {
    std::string body, out;
    put_u32(body, static_cast<std::uint32_t>(key.size()));
    put_u32(body, value ? static_cast<std::uint32_t>(value->size()) : kErase);
    body += key;
    if (value) body += *value;
    put_u32(out, checksum(body));
    return out + body;
}

struct Replay {
    std::map<std::string, std::string> data;
    std::size_t valid = 0;                           // bytes up to the end of the last good record
};
inline Replay replay(std::string_view log) {
    Replay out;
    while (true) {
        const std::string_view rest = log.substr(out.valid);
        if (rest.size() < 12) return out;
        const std::uint32_t key_size = get_u32(rest.substr(4)), value_size = get_u32(rest.substr(8));
        const std::uint64_t body = std::uint64_t{key_size} + (value_size == kErase ? 0 : value_size);
        if (body > rest.size() - 12) return out;
        const std::size_t size = 12 + static_cast<std::size_t>(body);
        if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) return out;
        std::string key(rest.substr(12, key_size));
        if (value_size == kErase) out.data.erase(key);
        else out.data.insert_or_assign(std::move(key), std::string(rest.substr(12 + key_size, value_size)));
        out.valid += size;
    }
}

class Store {
public:
    explicit Store(std::filesystem::path path) : path_(std::move(path)) {
        {
            std::ifstream in(path_, std::ios::binary);
            const std::string log{std::istreambuf_iterator<char>(in), {}};
            Replay found = replay(log);
            data_ = std::move(found.data);
            file_bytes_ = found.valid;
            if (found.valid < log.size()) std::filesystem::resize_file(path_, found.valid);
        }
        for (const auto& [key, value] : data_) live_bytes_ += record_size(key, value);
        open_log();
        compact_if_needed();
    }

    void set(const std::string& key, const std::string& value) {
        append(encode(key, value));
        auto [it, added] = data_.try_emplace(key, value);
        if (!added) {
            live_bytes_ -= record_size(key, it->second);
            it->second = value;
        }
        live_bytes_ += record_size(key, value);
        compact_if_needed();
    }

    bool erase(const std::string& key) {
        auto it = data_.find(key);
        if (it == data_.end()) return false;
        append(encode(key, std::nullopt));
        live_bytes_ -= record_size(it->first, it->second);
        data_.erase(it);
        compact_if_needed();
        return true;
    }

    std::optional<std::string> get(const std::string& key) const {
        auto it = data_.find(key);
        if (it == data_.end()) return std::nullopt;
        return it->second;
    }
    std::size_t size() const { return data_.size(); }

private:
    static std::size_t record_size(const std::string& key, const std::string& value) {
        return 12 + key.size() + value.size();
    }
    void open_log() {
        log_.open(path_, std::ios::binary | std::ios::app);
        if (!log_) throw std::runtime_error("cannot open " + path_.string());
    }
    void append(const std::string& record) {         // the file first, then memory
        log_ << record << std::flush;
        if (!log_) throw std::runtime_error("cannot write " + path_.string());
        file_bytes_ += record.size();
    }
    void compact_if_needed() {
        if (file_bytes_ <= 4096 + 2 * live_bytes_) return;
        std::filesystem::path tmp = path_;
        tmp += ".tmp";
        std::ofstream out(tmp, std::ios::binary | std::ios::trunc);
        for (const auto& [key, value] : data_) out << encode(key, value);
        out.close();
        if (!out) throw std::runtime_error("cannot write " + tmp.string());
        log_.close();
        std::filesystem::rename(tmp, path_);
        open_log();                                  // the old stream belonged to the replaced file
        file_bytes_ = live_bytes_;
    }

    std::filesystem::path path_;
    std::map<std::string, std::string> data_;
    std::ofstream log_;
    std::size_t file_bytes_ = 0;                     // records in the file, garbage included
    std::size_t live_bytes_ = 0;                     // what a freshly compacted file would hold
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(ops, churn):
    data, out = {}, []
    for op in ops:
        kind = op[0]
        if kind == "set":
            data[op[1]] = op[2]
        elif kind == "erase":
            out.append(data.pop(op[1], None) is not None)
        elif kind == "get":
            out.append(data.get(op[1]))
        elif kind == "size":
            out.append(len(data))
        # kill, tail, flip and tmp damage only what comes after the last change
    if churn:
        out += [5000, "v59999", True]
    return out


KILL = ["kill"]
CASES = {
    "set, get and erase": [["set", "a", "1"], ["set", "b", "2"], ["get", "a"], ["get", "c"], ["erase", "a"], ["erase", "a"], ["get", "a"], ["size"]],
    "replace a value": [["set", "a", "1"], ["set", "a", "22"], ["get", "a"], ["size"], KILL, ["get", "a"], ["size"]],
    "a killed store is read back": [["set", "a", "1"], ["set", "b", "two words"], ["erase", "a"], KILL, ["get", "a"], ["get", "b"], ["size"]],
    "empty keys and values": [["set", "", "x"], ["set", "y", ""], KILL, ["get", ""], ["get", "y"], ["size"]],
    "a torn record at the end": [["set", "a", "1"], ["tail", "0102030405"], KILL, ["get", "a"], ["size"]],
    "writes after a recovery are kept": [["set", "a", "1"], ["tail", "0102030405060708090a0b0c0d0e"], KILL, ["set", "b", "2"], KILL, ["get", "a"], ["get", "b"], ["size"]],
    "zeros at the end": [["set", "a", "1"], ["tail", "00" * 40], KILL, ["set", "b", "2"], ["erase", "a"], KILL, ["get", "a"], ["get", "b"]],
    "a temporary file from an earlier crash": [["set", "a", "1"], ["tmp"], KILL, ["get", "a"], ["size"]],
    "the file stays small when one key changes": [["set", "k", "x" * 100 + str(i)] for i in range(300)] + [["get", "k"], KILL, ["get", "k"], ["set", "z", "1"], KILL, ["get", "z"], ["size"]],
    "the file shrinks after erasing": [["set", f"k{i}", "x" * 200] for i in range(100)] + [["erase", f"k{i}"] for i in range(100)] + [["size"], ["set", "a", "1"], KILL, ["get", "a"], ["size"]],
    "erasing a missing key writes nothing": [["set", "a", "1"]] + [["erase", "nope"]] * 50 + [KILL, ["size"]],
}


def cases():
    return [{"ops": ops, "churn": False, "_name": name} for name, ops in CASES.items()] + [
        {"ops": [], "churn": True, "_name": "60 000 changes on 5 000 keys"}]


def build():
    return Problem(slug="kv_store", title="A store that survives crashes", difficulty="hard",
                   summary="log-structured storage, crash recovery, compaction, atomic rename, amortized cost",
                   params=["ops", "churn"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <memory>
#include <random>
#include <stdexcept>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

namespace fs = std::filesystem;

struct Folder {                                          // a fresh folder, removed at the end
    fs::path path = fs::temp_directory_path() / ("kv-" + std::to_string(std::random_device{}()) + std::to_string(std::random_device{}()));
    Folder() { fs::create_directories(path); }
    ~Folder() { std::error_code ignored; fs::remove_all(path, ignored); }
};

std::string read_all(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), {}};
}

class Tester {
public:
    Tester() : store_(std::make_unique<Store>(file())) {}

    Store& store() { return *store_; }
    void kill() {                                        // what is in the file now is all that survives
        const std::string bytes = read_all(file());
        const bool tmp = fs::exists(tmp_file());
        const std::string tmp_bytes = tmp ? read_all(tmp_file()) : "";
        ++generation_;
        std::ofstream(file(), std::ios::binary) << bytes;
        if (tmp) std::ofstream(tmp_file(), std::ios::binary) << tmp_bytes;
        old_.push_back(std::move(store_));               // still open: it is destroyed after the test
        store_ = std::make_unique<Store>(file());
    }
    void tail(const std::string& hex) {
        std::ofstream out(file(), std::ios::binary | std::ios::app);
        for (std::size_t i = 0; i < hex.size(); i += 2) out << static_cast<char>(std::stoi(hex.substr(i, 2), nullptr, 16));
    }
    void leave_tmp() { std::ofstream(tmp_file(), std::ios::binary) << "half a rewri"; planted_ = true; }
    std::uintmax_t file_size() const { return fs::exists(file()) ? fs::file_size(file()) : 0; }
    void check_file(std::size_t live) {
        const auto size = file_size();
        if (size > 4096 + 3 * live)
            throw std::runtime_error("the file has " + std::to_string(size) + " bytes; the live records need only " + std::to_string(live));
        if (!planted_ && fs::exists(tmp_file())) throw std::runtime_error("a .tmp file was left behind");
    }

private:
    fs::path file() const { return folder_.path / ("store" + std::to_string(generation_)); }
    fs::path tmp_file() const { fs::path p = file(); return p += ".tmp"; }
    Folder folder_;
    int generation_ = 0;
    bool planted_ = false;
    std::vector<std::unique_ptr<Store>> old_;
    std::unique_ptr<Store> store_;
};

int main() {
    return gym::serve([](const gym::Json& args) {
        const auto& ops = args[0];
        const bool churn = gym::as<bool>(args[1]);
        return gym::timed([&] {
            Tester tester;
            std::map<std::string, std::string> model;
            std::size_t live = 0;
            auto change = [&](const std::string& key, const std::optional<std::string>& value) {
                if (auto it = model.find(key); it != model.end()) {
                    live -= 12 + key.size() + it->second.size();
                    model.erase(it);
                }
                if (value) {
                    model[key] = *value;
                    live += 12 + key.size() + value->size();
                }
            };
            std::string out = "[";
            auto put = [&](const auto& x) { out += (out.size() > 1 ? "," : "") + gym::dump(x); };
            for (const auto& op : gym::as<std::vector<std::vector<std::string>>>(ops)) {
                const std::string& kind = op[0];
                if (kind == "set") { tester.store().set(op[1], op[2]); change(op[1], op[2]); }
                else if (kind == "erase") {
                    const auto before = tester.file_size();
                    const bool erased = tester.store().erase(op[1]);
                    if (!erased && tester.file_size() != before) throw std::runtime_error("erasing a missing key changed the file");
                    put(erased);
                    change(op[1], std::nullopt);
                }
                else if (kind == "get") put(tester.store().get(op[1]));
                else if (kind == "size") put(tester.store().size());
                else if (kind == "kill") tester.kill();
                else if (kind == "tail") tester.tail(op[1]);
                else tester.leave_tmp();
                if (kind != "tail") tester.check_file(live);
            }
            if (churn) {
                for (int i = 0; i < 60'000; ++i) {
                    const std::string key = "key-" + std::to_string(i % 5000), value = "v" + std::to_string(i);
                    tester.store().set(key, value);
                    change(key, value);
                    if (i % 100 == 0) tester.check_file(live);
                }
                tester.kill();
                put(tester.store().size());
                put(tester.store().get("key-4999"));
                bool same = true;
                for (const auto& [key, value] : model) same = same && tester.store().get(key) == value;
                put(same);
            }
            return gym::Raw{out + "]"};
        });
    });
}
```

### Editorial
The file is the truth and the map is a cache of it. Every change goes to the file first, so if the write throws, memory hasn't promised anything the file doesn't hold.

Two counters make compaction cheap. `live_bytes_` is what a fresh file would need and changes by one record per operation; `file_bytes_` also counts garbage. The store rewrites when more than half of a large file is garbage. A rewrite costs `live` bytes, and at least that much garbage was appended since the last one, so each operation pays a constant share: amortized O(1), like the growth of a `std::vector`. The 4096 bytes keep a tiny store from rewriting all the time.

The order in the constructor matters: replay, cut the damaged tail, then open for appending. A store that appends after the damage works until the next restart, and then loses everything written since the last one. That is why the test writes after a recovery and restarts again.

The two classic compaction bugs are writing over the file in place, which loses all data if the process dies halfway, and appending to the old stream after the rename, which writes to a file that no longer has a name.

What a real store adds: `fsync` of the file before the rename and of its folder after it; group commit, so that many writers share one `fsync`; an index of file positions instead of values in memory (Bitcask); and sorted files with merges, so that keys needn't fit in memory (LevelDB, RocksDB). All of them start from this log.

# 18 · Concurrency
Threads, mutexes, condition variables, atomics and lock-free hand-off.

## Threads, atomics and stop tokens
id: cpp20_workers
minutes: 11
summary: Data races, mutexes, atomics, condition variables, jthread cancellation, async and coroutines.
concepts: C++20, jthread, atomics, mutex, condition_variable, async, coroutines

```cpp
#include <atomic>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <future>
#include <iostream>
#include <mutex>
#include <numeric>
#include <queue>
#include <thread>
#include <vector>

int main() {
    std::atomic<long long> hits{0};
    long long total = 0;
    std::mutex m;
    {
        std::vector<std::jthread> pool;          // jthread joins in its destructor
        for (int t = 0; t < 4; ++t) {
            pool.emplace_back([&, t] {
                long long local = 0;             // work on private data, publish once
                for (int i = 0; i < 100000; ++i) { local += t; hits.fetch_add(1, std::memory_order_relaxed); }
                std::scoped_lock lock(m);        // compound update under a mutex
                total += local;
            });
        }
    }                                            // all four threads joined here
    assert(hits == 400000 && total == 600000);

    std::queue<int> q;
    std::condition_variable cv;
    std::vector<int> got;
    std::jthread consumer([&](std::stop_token stop) {
        std::unique_lock lock(m);
        while (true) {
            cv.wait_for(lock, std::chrono::milliseconds(10), [&] { return !q.empty() || stop.stop_requested(); });
            while (!q.empty()) { got.push_back(q.front()); q.pop(); }
            if (stop.stop_requested()) return;   // cooperative cancellation
        }
    });
    for (int i = 1; i <= 3; ++i) {
        { std::scoped_lock lock(m); q.push(i); }
        cv.notify_one();
    }
    consumer.request_stop();
    consumer.join();
    assert((got == std::vector<int>{1, 2, 3}));

    std::vector<int> data(1000);
    std::iota(data.begin(), data.end(), 1);
    auto half = std::async(std::launch::async, [&] { return std::accumulate(data.begin(), data.begin() + 500, 0LL); });
    long long rest = std::accumulate(data.begin() + 500, data.end(), 0LL);
    std::cout << half.get() + rest << '\n';      // get() waits and returns the result
}
```

The program prints `500500`.

Two threads accessing the same memory, at least one writing, without synchronization, is a **data race**, and a data race is undefined behavior: not "a stale value", but anything. Build with `-fsanitize=thread` to find them. Synchronize with one of:

- `std::mutex` with `std::scoped_lock`, for compound state. Keep the critical section short and never call unknown code while holding it.
- `std::atomic<T>` for a single value. `fetch_add` is one indivisible read-modify-write; `x = x + 1` on an atomic is two separate operations and loses updates. `memory_order_relaxed` is enough for a counter nobody uses to order other data.
- A queue with a `std::condition_variable`, for handing work between threads. Always wait with a predicate, which handles spurious wakeups.

The fastest shared state is none: give each thread its own partial result and combine once, as `local` does above.

A `std::thread` that is still joinable when destroyed calls `std::terminate`. C++20's `std::jthread` requests stop and joins in its destructor. Stopping is cooperative: the worker must check its `std::stop_token`, and a worker blocked without a timeout never sees the request. `std::async` runs a function and returns a `std::future`; `get()` waits for the result and rethrows any exception.

A **coroutine** (`co_await`, `co_return`) suspends and resumes a function with its locals intact. It doesn't create a thread: what resumes it, and on which thread, is up to the awaitable and the library you use (C++23 adds `std::generator`).

## Count with worker threads
id: parallel_histogram
difficulty: medium
minutes: 25
concepts: std::thread, jthread, data races, sharding

Count how many values fall into each of `buckets` equal-width buckets over `[0, limit)` (`bucket = value * buckets / limit`), using `workers` threads. Values are in `[0, limit)`. There can be 20 000 000 values.

Give each thread its own slice of the input and its own count array, and add the arrays after joining. One shared array with a mutex serializes the threads, and plain `++counts[b]` from several threads is a data race, which the grader reports (it compiles with `-fsanitize=thread`).

### Hints
- `std::vector<std::thread> pool;` then `pool.emplace_back([&, w] { ... });` and `for (auto& t : pool) t.join();` (or `std::jthread`, which joins in its destructor).
- Slice `w` covers `[n * w / workers, n * (w + 1) / workers)`.
- `std::vector<std::vector<long long>> local(workers, std::vector<long long>(buckets));`

### Starter
```cpp
#include <vector>

std::vector<long long> solve(const std::vector<int>& values, int buckets, long long limit, int workers) {
    return std::vector<long long>(buckets);
}
```

### Solution
```cpp
#include <thread>
#include <vector>

std::vector<long long> solve(const std::vector<int>& values, int buckets, long long limit, int workers) {
    const std::size_t n = values.size();
    std::vector<std::vector<long long>> local(workers, std::vector<long long>(buckets));
    {
        std::vector<std::jthread> pool;
        for (int w = 0; w < workers; ++w) {
            pool.emplace_back([&, w] {
                auto& mine = local[w];
                for (std::size_t i = n * w / workers; i < n * (w + 1) / workers; ++i) {
                    ++mine[values[i] * static_cast<long long>(buckets) / limit];
                }
            });
        }
    }  // every jthread joins here
    std::vector<long long> total(buckets);
    for (const auto& part : local) {
        for (int b = 0; b < buckets; ++b) total[b] += part[b];
    }
    return total;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem

def reference(values, buckets, limit, workers):
    out = [0] * buckets
    for v in values:
        out[v * buckets // limit] += 1
    return out

def big(seed=0):
    rng = random.Random(seed)
    return {"values": [rng.randrange(1_000_000) for _ in range(2_000_000)], "buckets": 64, "limit": 1_000_000, "workers": 4}

CASES = [
        [[0, 1, 2, 3, 9], 2, 10, 2],
        [[], 3, 5, 4],
        [[4, 4, 4], 1, 5, 8],
        [[999999999, 0], 4, 1000000000, 3],
        [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99], 10, 100, 7],
]


def cases():
    extra = globals().get("extra")
    return [dict(zip(['values', 'buckets', 'limit', 'workers'], c)) for c in CASES] + (extra() if extra else [])


def build():
    return Problem(slug='parallel_histogram', title='Count with worker threads', difficulty='medium',
                   summary='std::thread, jthread, data races, sharding', params=['values', 'buckets', 'limit', 'workers'], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 400})
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto values = gym::as<std::vector<int>>(args[0]);
        auto buckets = gym::as<int>(args[1]);
        auto limit = gym::as<long long>(args[2]);
        auto workers = gym::as<int>(args[3]);
        return gym::timed([&] { return solve(values, buckets, limit, workers); });
    });
}
```

### Editorial
Each thread writes only its own array, so there is nothing to lock, and the join is the synchronization point: after it, every thread's writes are visible. Note `values[i] * buckets` would overflow `int` for values near 2³¹, hence the `long long` cast. `std::jthread` (C++20) joins in its destructor, so leaving the block waits for all workers even if a later `emplace_back` throws.

## Read a data race report
id: cpp_race_report
minutes: 7
summary: What ThreadSanitizer prints, why check-then-act needs one lock, and why reads need it too.
concepts: ThreadSanitizer, data race, check-then-act, mutable mutex, scoped_lock

```cpp
#include <iostream>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

class Registry {
public:
    // Look up and insert under the same lock. Two locked steps with a gap between them would let
    // two threads both see "missing" and create the same id.
    int id_of(const std::string& name) {
        std::scoped_lock lock(m_);
        auto [it, added] = ids_.try_emplace(name, static_cast<int>(ids_.size()));
        return it->second;
    }
    std::size_t size() const {
        std::scoped_lock lock(m_);                   // reading while another thread writes is a race too
        return ids_.size();
    }

private:
    mutable std::mutex m_;                           // mutable: const members lock it
    std::map<std::string, int> ids_;                 // guarded by m_
};

int main() {
    Registry registry;
    std::vector<std::jthread> threads;
    for (int t = 0; t < 4; ++t) {
        threads.emplace_back([&registry] {
            for (int i = 0; i < 100; ++i) registry.id_of("worker-" + std::to_string(i % 10));
        });
    }
    threads.clear();                                 // join
    std::cout << registry.size() << '\n';
}
```

The program prints `10`.

Delete the lock in `id_of` and the program still says 10 most of the time. Built with `-g -fsanitize=thread`, it reports the race even in a run where nothing went wrong:

```text
WARNING: ThreadSanitizer: data race
  Write of size 8 at 0x7b0400000808 by thread T2:
    #0 Registry::id_of(...) registry.cpp:14
  Previous read of size 8 at 0x7b0400000808 by thread T1:
    #0 Registry::id_of(...) registry.cpp:14
SUMMARY: ThreadSanitizer: data race registry.cpp:14 in Registry::id_of(...)
```

ThreadSanitizer records which thread touched each address and what synchronized them (mutexes, atomics, thread start and join). It reports two accesses, at least one a write, with nothing ordering them. So a report isn't a guess about timing: the race exists even if this run got away with it. It sees only code that runs, though, so the test has to exercise both threads.

Read a report from both ends. The two stacks are the two accesses. Ask what should have ordered them: usually one of them is missing a lock the other has.

- **Reads count.** `size()` without the lock races with `id_of`, although it changes nothing.
- **Check-then-act** has to be one critical section. "Is it there? No. Insert it." with the lock released in between is a logic error that ThreadSanitizer can't see, because each access is locked.
- **The container, not the element.** Two threads may write different elements of a `std::vector`. An insert into a map or vector changes its structure and conflicts with every other access.

ThreadSanitizer makes programs roughly 5 to 15 times slower and can't be combined with AddressSanitizer. Run it on the tests that start threads. The thread labs in this course are graded with it.

## Fix the race: count hits per page
id: fix_hit_counter
difficulty: medium
minutes: 12
concepts: debugging, data races, std::mutex, check-then-act, ThreadSanitizer

Request threads call `hit(path)` for every page view while a dashboard thread calls `hits(path)` and `total()`. The author tried to keep the lock short: look the path up first, lock only to change something. Counts are now too low, and once a week the process crashes.

Submit the code to see the report, then fix `HitCounter`. All three members may be called from any thread. The grader compiles with `-fsanitize=thread`, and checks the counts after 8 threads have hit the same pages in the same order.

### Hints
- The first report names the lookup in `hit` and an insert in another thread. Which of them holds the lock?
- Fixing `hit` reveals another report. Every member that touches `counts_` needs the lock, `const` ones included.
- `++counts_[path]` under one lock replaces both branches.

### Starter
```cpp
#include <mutex>
#include <string>
#include <unordered_map>

class HitCounter {
public:
    void hit(const std::string& path) {
        auto it = counts_.find(path);
        if (it == counts_.end()) {
            std::scoped_lock lock(m_);
            counts_[path] = 1;
        } else {
            std::scoped_lock lock(m_);
            ++it->second;
        }
    }

    long long hits(const std::string& path) const {
        auto it = counts_.find(path);
        return it == counts_.end() ? 0 : it->second;
    }

    long long total() const {
        long long sum = 0;
        for (const auto& [path, count] : counts_) sum += count;
        return sum;
    }

private:
    mutable std::mutex m_;
    std::unordered_map<std::string, long long> counts_;
};
```

### Solution
```cpp
#include <mutex>
#include <string>
#include <unordered_map>

class HitCounter {
public:
    void hit(const std::string& path) {
        std::scoped_lock lock(m_);                   // lookup and change are one step
        ++counts_[path];
    }

    long long hits(const std::string& path) const {
        std::scoped_lock lock(m_);
        auto it = counts_.find(path);
        return it == counts_.end() ? 0 : it->second;
    }

    long long total() const {
        std::scoped_lock lock(m_);
        long long sum = 0;
        for (const auto& [path, count] : counts_) sum += count;
        return sum;
    }

private:
    mutable std::mutex m_;
    std::unordered_map<std::string, long long> counts_;   // guarded by m_
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(threads, pages, rounds, together):
    """[hits on the first page, hits on a page nobody saw, total, the dashboard only ever saw counts grow]"""
    return [threads * rounds if pages else 0, 0, threads * rounds * pages, True]


CASES = [[1, 3, 2], [1, 0, 1], [2, 200, 5], [8, 500, 5], [8, 1, 1000]]


def cases():
    # `together`: the threads wait for each other before every hit and an insert takes 2 ms, so several find a
    # new page missing at once. The counts then come out wrong even on a grader without ThreadSanitizer.
    return [dict(zip(["threads", "pages", "rounds"], c), together=False) for c in CASES] + [
        {"threads": 8, "pages": 50, "rounds": 1, "together": True, "_name": "8 threads open every new page at the same moment"}]


def build():
    return Problem(slug="fix_hit_counter", title="Fix the race: count hits per page", difficulty="medium",
                   summary="debugging, data races, std::mutex, check-then-act, ThreadSanitizer",
                   params=["threads", "pages", "rounds", "together"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <latch>
#include <new>
#include <thread>
#include "gym_io.hpp"
#include "solution.cpp"

thread_local bool slow_new = false;                  // the map's insert allocates: hold it there for a moment

void* operator new(std::size_t n) {
    if (slow_new) std::this_thread::sleep_for(std::chrono::milliseconds(2));
    if (void* p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

int main() {
    return gym::serve([](const gym::Json& args) {
        auto threads = gym::as<int>(args[0]), pages = gym::as<int>(args[1]), rounds = gym::as<int>(args[2]);
        const bool together = gym::as<bool>(args[3]);
        return gym::timed([&] {
            HitCounter counter;
            bool grows = true;
            std::latch start(threads + 1);
            std::atomic<int> arrived{0}, running{threads};
            std::atomic<bool> reading{false};
            // The dashboard reads from before the first hit until after the last one, however busy the machine is.
            // Relaxed: these flags must not order the threads, or ThreadSanitizer would miss an unlocked read.
            constexpr auto relaxed = std::memory_order_relaxed;
            {
                std::vector<std::jthread> workers;
                for (int t = 0; t < threads; ++t) {
                    workers.emplace_back([&] {
                        start.arrive_and_wait();
                        while (!reading.load(relaxed)) std::this_thread::yield();
                        for (int r = 0; r < rounds; ++r)
                            for (int p = 0; p < pages; ++p) {
                                const std::string path = "/page/" + std::to_string(p);
                                if (together) {
                                    const int all = (arrived.fetch_add(1) / threads + 1) * threads;
                                    while (arrived.load() < all) std::this_thread::yield();
                                }
                                slow_new = together;
                                counter.hit(path);
                                slow_new = false;
                            }
                        running.fetch_sub(1, relaxed);
                    });
                }
                std::jthread dashboard([&] {
                    start.arrive_and_wait();
                    long long hits = 0, total = 0;
                    for (int i = 0; i < 50 || running.load(relaxed) > 0; ++i) {
                        long long h = counter.hits("/page/0"), t = counter.total();
                        grows = grows && h >= hits && t >= total && t >= h;
                        hits = h;
                        total = t;
                        reading.store(true, relaxed);
                    }
                });
            }
            return gym::Raw{"[" + gym::dump(counter.hits("/page/0")) + "," + gym::dump(counter.hits("/none")) + "," +
                            gym::dump(counter.total()) + "," + gym::dump(grows) + "]"};
        });
    });
}
```

### Editorial
Three things were wrong, and one habit fixes them all: every access to `counts_` happens under `m_`.

1. The `find` in `hit` ran without the lock while another thread inserted. An insert can rehash the table, so the lookup walks freed buckets: that's the weekly crash.
2. Two threads could both find a path missing, and the second `counts_[path] = 1` erased the first one's hits. Moving only the `find` under its own lock would silence ThreadSanitizer and keep this bug, because the lock is released between the check and the insert.
3. `hits` and `total` read without the lock. They are `const`, but `const` doesn't mean safe to call while someone else writes. The mutex is `mutable` so that they can lock it.

The critical section is already short: one hash lookup. If profiling shows contention, split the map into shards by hash, each with its own mutex, or count per thread and merge, as in the previous lab. A `std::shared_mutex` helps only when reads dominate and take long.

## Wait for a condition: condition_variable
id: cpp_condition_variable
minutes: 8
summary: Block a thread until shared state changes, with a mutex, a predicate and notify; shut down cleanly.
concepts: std::condition_variable, std::mutex, unique_lock, predicates, shutdown

```cpp
#include <cassert>
#include <condition_variable>
#include <iostream>
#include <mutex>
#include <optional>
#include <queue>
#include <thread>
#include <vector>

class Inbox {                                       // unbounded, closable
public:
    void put(int x) {
        {
            std::lock_guard lock(m_);
            items_.push(x);
        }
        ready_.notify_one();                        // wake one waiting reader
    }
    std::optional<int> take() {
        std::unique_lock lock(m_);
        ready_.wait(lock, [&] { return !items_.empty() || closed_; });   // re-checked after every wake-up
        if (items_.empty()) return std::nullopt;    // closed and drained
        int x = items_.front();
        items_.pop();
        return x;
    }
    void close() {
        {
            std::lock_guard lock(m_);
            closed_ = true;
        }
        ready_.notify_all();                        // every reader must see it
    }

private:
    std::mutex m_;
    std::condition_variable ready_;
    std::queue<int> items_;
    bool closed_ = false;
};

int main() {
    Inbox inbox;
    std::vector<long long> sums(3, 0);
    std::vector<std::jthread> readers;
    for (int r = 0; r < 3; ++r) {
        readers.emplace_back([&inbox, &sums, r] {
            while (auto x = inbox.take()) sums[r] += *x;
        });
    }
    for (int i = 1; i <= 1000; ++i) inbox.put(i);
    inbox.close();
    readers.clear();                                // jthread joins in its destructor
    std::cout << sums[0] + sums[1] + sums[2] << '\n';
}
```

The program prints `500500`.

A **condition variable** lets a thread sleep until another thread changes shared state. The state (`items_`, `closed_`) is guarded by a mutex. The waiter holds a `std::unique_lock` and calls `wait(lock, predicate)`, which releases the lock while asleep and takes it back before returning. The predicate is re-checked on every wake-up, so spurious wake-ups and lost races are handled. Always wait with a predicate.

The writer changes the state **under the lock**, then calls `notify_one()` (one waiter can use the change) or `notify_all()` (all of them must re-check, as on shutdown). Notifying after releasing the lock avoids waking a thread that immediately blocks on the mutex. Changing the state without the lock can lose a wake-up.

Shutdown is part of the protocol. `close()` sets a flag and wakes everyone. `take()` returns items until the queue is drained and only then reports the end, so nothing put before `close` is lost. A bounded queue adds a second condition variable for writers waiting on "not full". `std::jthread` joins in its destructor, so clearing the vector waits for all readers.

## Build a bounded blocking queue
id: blocking_queue
difficulty: hard
minutes: 30
concepts: std::mutex, std::condition_variable, std::optional, shutdown, backpressure

Worker pools hand jobs from producers to consumers through a bounded queue: a full queue makes producers wait (backpressure) instead of growing memory without limit. Implement `class BoundedQueue`:

- `explicit BoundedQueue(std::size_t capacity)`, capacity ≥ 1.
- `bool push(int x)`: wait while the queue is full and open, then append `x` and return `true`. Return `false` without adding if the queue is closed (also when it closes while waiting).
- `std::optional<int> pop()`: wait while the queue is empty and open. Return the oldest item, or `std::nullopt` once the queue is closed **and** empty: items pushed before `close` are still delivered.
- `void close()`: wake every waiting thread. Closing twice is harmless.
- `std::size_t size() const`.

All members are called concurrently. The grader runs up to 8 producers and 8 consumers on queues of capacity 1 to 64 and checks that every item arrives exactly once, that `size()` never exceeds the capacity, and that there is no data race (it compiles with `-fsanitize=thread`). Bench pushes 400 000 items. It also replays single-threaded sequences of calls that never need to wait.

### Hints
- One `std::mutex` guards a `std::deque<int>` and a `closed_` flag. Two `std::condition_variable`s: `not_full_` (producers wait) and `not_empty_` (consumers wait).
- Always wait with a predicate: `not_full_.wait(lock, [&] { return closed_ || q_.size() < cap_; });` It re-checks after spurious wakeups.
- After a push, `not_empty_.notify_one()`; after a pop, `not_full_.notify_one()`; on close, `notify_all()` on both. `size()` is `const`, so the mutex must be `mutable`.

### Starter
```cpp
#include <cstddef>
#include <optional>

class BoundedQueue {
public:
    explicit BoundedQueue(std::size_t capacity) {}
    bool push(int x) { return false; }
    std::optional<int> pop() { return std::nullopt; }
    void close() {}
    std::size_t size() const { return 0; }
};
```

### Solution
```cpp
#include <condition_variable>
#include <cstddef>
#include <deque>
#include <mutex>
#include <optional>

class BoundedQueue {
public:
    explicit BoundedQueue(std::size_t capacity) : cap_(capacity) {}

    bool push(int x) {
        std::unique_lock lock(m_);
        not_full_.wait(lock, [&] { return closed_ || q_.size() < cap_; });
        if (closed_) return false;
        q_.push_back(x);
        lock.unlock();                    // wake the consumer after releasing the lock
        not_empty_.notify_one();
        return true;
    }

    std::optional<int> pop() {
        std::unique_lock lock(m_);
        not_empty_.wait(lock, [&] { return closed_ || !q_.empty(); });
        if (q_.empty()) return std::nullopt;   // closed and drained
        int x = q_.front();
        q_.pop_front();
        lock.unlock();
        not_full_.notify_one();
        return x;
    }

    void close() {
        {
            std::scoped_lock lock(m_);
            closed_ = true;
        }
        not_full_.notify_all();
        not_empty_.notify_all();
    }

    std::size_t size() const {
        std::scoped_lock lock(m_);
        return q_.size();
    }

private:
    mutable std::mutex m_;
    std::condition_variable not_full_, not_empty_;
    std::deque<int> q_;
    std::size_t cap_;
    bool closed_ = false;
};
```

### Files
```python file=problem.py
from collections import deque

from gymkit.spec import Problem


def reference(capacity, ops, threads):
    if threads:
        producers, per, consumers = threads
        n = producers * per
        return [n, n * (n - 1) // 2, True]
    q, closed, out = deque(), False, []
    for op in ops:
        if op[0] == "push":
            if closed:
                out.append(False)
            else:
                q.append(op[1])
                out.append(True)
        elif op[0] == "pop":
            out.append(q.popleft() if q else None)
        elif op[0] == "close":
            closed = True
        else:
            out.append(len(q))
    return out


def big():
    return {"capacity": 16, "ops": [], "threads": [8, 50_000, 8]}


CASES = [
        [2, [["push", 1], ["push", 2], ["size"], ["pop"], ["push", 3], ["pop"], ["pop"], ["size"]], []],
        [3, [["push", 5], ["close"], ["push", 6], ["size"], ["pop"], ["pop"], ["pop"], ["close"], ["push", 7]], []],
        [1, [["close"], ["pop"], ["size"]], []],
        [1, [], [1, 1000, 1]],
        [1, [], [4, 2_000, 4]],
        [64, [], [8, 5_000, 2]],
        [2, [], [2, 5_000, 8]],
]


def cases():
    return [dict(zip(['capacity', 'ops', 'threads'], c)) for c in CASES] + [
        {"capacity": 16, "ops": [], "threads": [8, 5_000, 8], "_name": "8 x 8 threads, 40k items"}]


def build():
    return Problem(slug='blocking_queue', title='Build a bounded blocking queue', difficulty='hard',
                   summary='std::mutex, std::condition_variable, std::optional, shutdown, backpressure',
                   params=['capacity', 'ops', 'threads'], reference=reference, functional_cases=cases,
                   performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include <atomic>
#include <thread>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<long long>(args[0]);
        auto ops = gym::as<gym::Json>(args[1]);
        auto threads = gym::as<std::vector<long long>>(args[2]);
        return gym::timed([&] {
            BoundedQueue q(static_cast<std::size_t>(capacity));
            std::string out = "[";
            auto put = [&](const std::string& v) { out += (out.size() > 1 ? "," : "") + v; };
            if (threads.empty()) {
                for (const gym::Json& op : ops.items) {
                    auto name = gym::as<std::string>(op.items[0]);
                    if (name == "push") put(gym::dump(q.push(gym::as<int>(op.items[1]))));
                    else if (name == "pop") put(gym::dump(q.pop()));
                    else if (name == "close") q.close();
                    else put(gym::dump(q.size()));
                }
                return gym::Raw{out + "]"};
            }
            long long producers = threads[0], per = threads[1], consumers = threads[2];
            std::atomic<bool> bound_ok{true};
            std::atomic<long long> count{0}, sum{0};
            std::vector<std::atomic<int>> seen(producers * per);
            {
                std::vector<std::jthread> cs;
                for (long long c = 0; c < consumers; ++c) {
                    cs.emplace_back([&] {
                        long long n = 0, s = 0;
                        while (auto x = q.pop()) {
                            if (q.size() > static_cast<std::size_t>(capacity)) bound_ok = false;
                            if (*x >= 0 && *x < producers * per) seen[*x].fetch_add(1);
                            ++n;
                            s += *x;
                        }
                        count += n;
                        sum += s;
                    });
                }
                {
                    std::vector<std::jthread> ps;
                    for (long long p = 0; p < producers; ++p) {
                        ps.emplace_back([&, p] {
                            for (long long i = 0; i < per; ++i) {
                                q.push(static_cast<int>(p * per + i));
                                if (q.size() > static_cast<std::size_t>(capacity)) bound_ok = false;
                            }
                        });
                    }
                }
                q.close();
            }
            for (auto& s : seen) if (s.load() != 1) bound_ok = false;
            return gym::Raw{"[" + gym::dump(count.load()) + "," + gym::dump(sum.load()) + "," +
                            gym::dump(bound_ok.load()) + "]"};
        });
    });
}
```

### Editorial
The queue state (items and the closed flag) lives under one mutex, and the two condition variables are just places to sleep until that state changes. Waiting with a predicate handles spurious wakeups and the race where another consumer takes the item first. Two details make shutdown correct: `close` must `notify_all`, because every sleeper needs to re-check the flag, and `pop` returns `nullopt` only when the queue is closed **and** empty, so nothing pushed before `close` is lost. Notifying after unlocking saves the woken thread from immediately blocking on the mutex the notifier still holds. With one condition variable instead of two, a producer could wake another producer instead of a consumer; it still works with `notify_all`, but every push then wakes everyone.

## Atomics and memory order
id: cpp_atomics
minutes: 11
summary: What atomics guarantee, acquire and release, publishing data between threads, compare-exchange, and false sharing.
concepts: std::atomic, memory_order, acquire, release, compare_exchange, false sharing, lock-free

```cpp
#include <atomic>
#include <cassert>
#include <iostream>
#include <new>
#include <thread>
#include <vector>

struct Message { int id; double price; };

int main() {
    Message slot{};                              // ordinary memory
    std::atomic<bool> ready{false};

    std::jthread producer([&] {
        slot = {42, 101.5};                      // 1. write the data
        ready.store(true, std::memory_order_release);   // 2. publish: earlier writes become visible...
    });
    std::jthread consumer([&] {
        while (!ready.load(std::memory_order_acquire)) {}   // 3. ...to whoever acquires the flag
        assert(slot.id == 42 && slot.price == 101.5);       // 4. guaranteed to see step 1
    });
    producer.join();
    consumer.join();

    std::atomic<int> best{0};                    // keep a maximum without a lock
    {
        std::vector<std::jthread> ts;
        for (int t = 1; t <= 4; ++t) {
            ts.emplace_back([&best, t] {
                for (int i = 0; i < 1000; ++i) {
                    int candidate = t * 1000 + i;
                    int cur = best.load(std::memory_order_relaxed);
                    while (cur < candidate && !best.compare_exchange_weak(cur, candidate)) {}   // retry with the new cur
                }
            });
        }
    }
    assert(best == 4999);

    struct alignas(64) Counter { std::atomic<long long> n{0}; };   // one cache line each: no false sharing
    std::vector<Counter> per_thread(2);
    {
        std::jthread a([&] { for (int i = 0; i < 100000; ++i) per_thread[0].n.fetch_add(1, std::memory_order_relaxed); });
        std::jthread b([&] { for (int i = 0; i < 100000; ++i) per_thread[1].n.fetch_add(1, std::memory_order_relaxed); });
    }
    static_assert(std::atomic<long long>::is_always_lock_free);
    std::cout << per_thread[0].n + per_thread[1].n << ' ' << best << '\n';
}
```

The program prints `200000 4999`.

An operation on a `std::atomic` is indivisible and never a data race. The **memory order** says what it guarantees about *other* memory:

| Order | Guarantees | Use for |
|---|---|---|
| `relaxed` | only this variable is consistent | counters, statistics |
| `release` (store) + `acquire` (load) | writes before the release are visible after an acquire that reads its value | publishing data: queues, flags, ring buffers |
| `seq_cst` (the default) | one global order of all seq_cst operations | when in doubt; correct and slightly slower |

Without the release/acquire pair, the consumer above could see `ready == true` and still read an old `slot`: both the compiler and the CPU reorder ordinary memory accesses. On x86 the hardware rarely shows it, which is why such bugs pass tests and fail on ARM. Build with `-fsanitize=thread` to catch them.

**Compare-exchange** is the building block of lock-free updates: `compare_exchange_weak(expected, desired)` stores `desired` only if the value still equals `expected`, and otherwise loads the current value into `expected` so the loop can retry.

**False sharing.** Cores exchange memory in 64-byte cache lines. Two threads writing different variables on the same line slow each other down as if they shared one variable. Pad hot per-thread data to its own line with `alignas(64)` (`std::hardware_destructive_interference_size` names the size).

Lock-free code is hard to get right; reach for it in single-producer/single-consumer queues and counters, measure, and use a mutex everywhere else.

## Build a lock-free SPSC ring buffer
id: spsc_ring
difficulty: hard
minutes: 30
concepts: std::atomic, acquire/release, ring buffers, lock-free, cache lines

A market-data handler passes ticks from the network thread to the strategy thread with no locks: one producer, one consumer. Implement `class SpscRing`:

- `explicit SpscRing(std::size_t capacity)`: holds up to `capacity` ints (`capacity ≥ 1`).
- `bool try_push(int x)`: called only by the producer thread. Returns `false` if full.
- `std::optional<int> try_pop()`: called only by the consumer thread. Returns `std::nullopt` if empty.

Both run at the same time and must never block. Code that uses a mutex, a condition variable or a semaphore doesn't compile here. Items come out in the order they went in.

The grader replays single-threaded sequences, then runs a producer and a consumer on rings of capacity 1 to 1024 and checks that every item arrives once, in order, and that there is no data race (it compiles with `-fsanitize=thread`, so a missing `release` or `acquire` fails even though x86 hides it). Bench pushes 5 million items.

### Hints
- Keep `std::atomic<std::size_t> head_` (next to read, written only by the consumer) and `tail_` (next to write, written only by the producer), counting up forever. The ring is full when `tail_ - head_ == capacity` and empty when they are equal; the slot is `index % capacity`.
- Producer: read `head_` with `acquire`, write the slot, then `tail_.store(t + 1, std::memory_order_release)`. Consumer: read `tail_` with `acquire`, read the slot, then `head_.store(h + 1, std::memory_order_release)`.
- Each thread may read its own index with `relaxed`. Put `head_` and `tail_` on different cache lines with `alignas(64)`.

### Starter
```cpp
#include <cstddef>
#include <optional>

class SpscRing {
public:
    explicit SpscRing(std::size_t capacity) {}
    bool try_push(int x) { return false; }
    std::optional<int> try_pop() { return std::nullopt; }
};
```

### Solution
```cpp
#include <atomic>
#include <cstddef>
#include <optional>
#include <vector>

class SpscRing {
public:
    explicit SpscRing(std::size_t capacity) : cap_(capacity), slots_(capacity) {}

    bool try_push(int x) {
        std::size_t t = tail_.load(std::memory_order_relaxed);   // only this thread writes tail_
        if (t - head_.load(std::memory_order_acquire) == cap_) return false;
        slots_[t % cap_] = x;
        tail_.store(t + 1, std::memory_order_release);           // publish the slot
        return true;
    }

    std::optional<int> try_pop() {
        std::size_t h = head_.load(std::memory_order_relaxed);   // only this thread writes head_
        if (h == tail_.load(std::memory_order_acquire)) return std::nullopt;
        int x = slots_[h % cap_];
        head_.store(h + 1, std::memory_order_release);           // hand the slot back
        return x;
    }

private:
    std::size_t cap_;
    std::vector<int> slots_;
    alignas(64) std::atomic<std::size_t> head_{0};
    alignas(64) std::atomic<std::size_t> tail_{0};
};
```

### Files
```python file=problem.py
from collections import deque

from gymkit.spec import Problem


def reference(capacity, ops, count):
    if count:
        return [count, count * (count - 1) // 2, True]
    q, out = deque(), []
    for op in ops:
        if op[0] == "push":
            if len(q) < capacity:
                q.append(op[1])
                out.append(True)
            else:
                out.append(False)
        else:
            out.append(q.popleft() if q else None)
    return out


def big():
    return {"capacity": 1024, "ops": [], "count": 5_000_000}

CASES = [
        [2, [["push", 1], ["push", 2], ["push", 3], ["pop"], ["push", 4], ["pop"], ["pop"], ["pop"]], 0],
        [1, [["pop"], ["push", 7], ["push", 8], ["pop"], ["pop"], ["push", 9], ["pop"]], 0],
        [3, [["push", i] for i in range(5)] + [["pop"]] * 4 + [["push", 10], ["push", 11], ["pop"], ["pop"], ["pop"]], 0],
        [1, [], 50_000],
        [7, [], 300_000],
        [64, [], 500_000],
]


def cases():
    return [dict(zip(['capacity', 'ops', 'count'], c)) for c in CASES] + [
        {"capacity": 1024, "ops": [], "count": 500_000, "_name": "500k items"}]


def build():
    return Problem(slug='spsc_ring', title='Build a lock-free SPSC ring buffer', difficulty='hard',
                   summary='std::atomic, acquire/release, ring buffers, lock-free, cache lines',
                   params=['capacity', 'ops', 'count'], reference=reference, functional_cases=cases,
                   performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include <bits/stdc++.h>  // every header that names a mutex, before the names below stop compiling
#include "gym_io.hpp"
#pragma GCC poison mutex recursive_mutex timed_mutex shared_mutex condition_variable condition_variable_any
#pragma GCC poison counting_semaphore binary_semaphore pthread_mutex_lock pthread_spin_lock
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto capacity = gym::as<long long>(args[0]);
        auto ops = gym::as<gym::Json>(args[1]);
        auto count = gym::as<long long>(args[2]);
        return gym::timed([&] {
            SpscRing ring(static_cast<std::size_t>(capacity));
            if (count == 0) {
                std::string out = "[";
                for (const gym::Json& op : ops.items) {
                    if (out.size() > 1) out += ",";
                    if (gym::as<std::string>(op.items[0]) == "push") out += gym::dump(ring.try_push(gym::as<int>(op.items[1])));
                    else out += gym::dump(ring.try_pop());
                }
                return gym::Raw{out + "]"};
            }
            long long received = 0, sum = 0;
            bool in_order = true;
            // Spin briefly, then let the other thread run: on a busy machine both may share one core.
            auto wait = [](int& tries) { if (++tries % 64 == 0) std::this_thread::yield(); };
            {
                std::jthread consumer([&] {
                    long long expect = 0;
                    int tries = 0;
                    while (expect < count) {
                        if (auto x = ring.try_pop()) {
                            if (*x != expect) in_order = false;
                            sum += *x;
                            ++expect;
                        } else {
                            wait(tries);
                        }
                    }
                    received = expect;
                });
                std::jthread producer([&] {
                    int tries = 0;
                    for (long long i = 0; i < count;) {
                        if (ring.try_push(static_cast<int>(i))) ++i;
                        else wait(tries);
                    }
                });
            }
            return gym::Raw{"[" + gym::dump(received) + "," + gym::dump(sum) + "," + gym::dump(in_order) + "]"};
        });
    });
}
```

### Editorial
Each index has exactly one writer, so no compare-exchange is needed: the producer owns `tail_`, the consumer owns `head_`, and each reads the other's index to know how far it may go. The release store of `tail_` publishes the slot write that came before it; the consumer's acquire load of `tail_` guarantees it then reads the new value, not a stale one. The same pair on `head_` tells the producer a slot is free to overwrite. Counting indices up forever (and taking `% cap_`) distinguishes full from empty without wasting a slot; a `size_t` won't wrap in practice. With a mutex this ring is several times slower under contention, and with plain `size_t` indices it is a data race that the optimizer is free to break, even if it passes on x86. Real implementations use a power-of-two capacity so `%` becomes a mask, and cache each other's index locally to touch the shared cache line less often.

# 19 · Modern concurrency: futures, stop tokens, semaphores and coroutines
Results and errors across threads, cooperative cancellation, C++20 coordination types, and coroutines.

## Futures, promises and async
id: cpp_futures
minutes: 8
summary: Get a result, or an exception, back from another thread with std::async, std::promise and std::packaged_task.
concepts: std::future, std::async, std::promise, std::packaged_task, exceptions

```cpp
#include <cassert>
#include <future>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <thread>
#include <utility>
#include <vector>

long long sum_range(const std::vector<int>& v, std::size_t from, std::size_t to) {
    return std::accumulate(v.begin() + from, v.begin() + to, 0LL);
}

int main() {
    std::vector<int> v(1'000'000, 3);

    // async: run a function on another thread and keep a future for its result
    auto left = std::async(std::launch::async, sum_range, std::cref(v), 0, v.size() / 2);
    long long right = sum_range(v, v.size() / 2, v.size());   // meanwhile, work here
    assert(left.get() + right == 3'000'000);                  // get() waits, once

    // promise: a thread that is already running sets the value later
    std::promise<std::string> config;
    std::future<std::string> ready = config.get_future();
    std::jthread loader([&config] { config.set_value("timeout=30"); });
    assert(ready.get() == "timeout=30");

    // packaged_task: wrap a callable now, run it wherever, read the future
    std::packaged_task<int(int)> square([](int x) {
        if (x < 0) throw std::invalid_argument("negative");
        return x * x;
    });
    std::future<int> bad = square.get_future();
    std::jthread worker(std::move(square), -4);
    std::string error;
    try {
        bad.get();                                  // the exception crossed the thread
    } catch (const std::invalid_argument& e) {
        error = e.what();
    }
    std::cout << error << '\n';
}
```

The program prints `negative`.

A `std::future<T>` is the receiving end of a one-shot channel: `get()` blocks until the value is there and returns it (once; a second `get()` is an error). `wait_for(duration)` waits with a timeout and reports `std::future_status::ready` or `timeout`. A `std::promise<T>` is the sending end: `set_value` or `set_exception`, exactly once.

`std::async(std::launch::async, f, args...)` starts `f` on a new thread and returns its future. Pass the policy explicitly: the default may run `f` lazily on the thread that calls `get()`. The future returned by `std::async` also blocks in its destructor until the task finishes, so `std::async(...);` without keeping the result runs synchronously. Arguments are copied; pass `std::cref(v)` to share a large vector.

`std::packaged_task<R(Args...)>` wraps a callable together with a promise. Calling it, on any thread, stores the result or the exception in its future. Thread pools queue packaged tasks: the caller keeps the future, a worker runs the task. An exception thrown by the task is not lost: `get()` rethrows it in the caller.

## Cooperative cancellation with stop tokens
id: cpp_stop_tokens
minutes: 7
summary: jthread passes a stop_token; workers check it, condition_variable_any wakes on it, and the destructor requests stop and joins.
concepts: std::jthread, std::stop_token, std::stop_callback, condition_variable_any

```cpp
#include <cassert>
#include <condition_variable>
#include <deque>
#include <iostream>
#include <mutex>
#include <stop_token>
#include <thread>
#include <vector>

int main() {
    std::mutex m;
    std::condition_variable_any work_ready;
    std::deque<int> jobs;
    std::vector<int> done;

    {
        std::jthread worker([&](std::stop_token stop) {   // jthread passes its token first
            std::unique_lock lock(m);
            while (true) {
                // waits for a job or a stop request; after a stop it still returns
                // true while jobs remain, so the queue drains before the thread exits
                if (!work_ready.wait(lock, stop, [&] { return !jobs.empty(); })) return;
                int job = jobs.front();
                jobs.pop_front();
                lock.unlock();
                done.push_back(job * 10);           // only this thread touches done until join
                lock.lock();
            }
        });
        for (int j = 1; j <= 3; ++j) {
            {
                std::lock_guard g(m);
                jobs.push_back(j);
            }
            work_ready.notify_one();
        }
    }                                               // ~jthread: request_stop(), then join()
    assert((done == std::vector<int>{10, 20, 30}));

    std::stop_source source;
    int callbacks = 0;
    std::stop_callback on_stop(source.get_token(), [&] { ++callbacks; });   // runs on request_stop
    source.request_stop();
    assert(callbacks == 1 && source.stop_requested());
    std::cout << done.size() << ' ' << callbacks << '\n';
}
```

The program prints `3 1`.

C++ has no way to kill a thread safely: it would leave locks held and objects half-built. Cancellation is **cooperative**: someone requests a stop, and the thread checks for it at points where stopping is safe.

`std::jthread` (C++20) owns a `std::stop_source`. If the thread function takes a `std::stop_token` as its first parameter, it receives one. `t.request_stop()` sets it, and the destructor calls `request_stop()` and then `join()`, so a forgotten `join` can't crash the program with `std::terminate` as it does for `std::thread`.

A loop checks `stop.stop_requested()`. A thread blocked on a condition variable must also be woken: `std::condition_variable_any::wait(lock, stop, pred)` returns when `pred` is true or a stop is requested, and returns `pred()`. So after the stop the worker above keeps taking jobs until the queue is empty, then returns: leaving the block drains the queue, every time, with no sleep. A plain `std::condition_variable` doesn't know about tokens. `std::stop_callback` runs a function when stop is requested, for example to close a socket another thread is blocked on.

## Build a thread pool with futures
id: thread_pool
difficulty: hard
minutes: 30
concepts: thread pools, std::packaged_task, std::future, condition variables, std::jthread

Starting a thread per request is slow and unbounded; servers run requests on a fixed pool of worker threads. Implement `class ThreadPool`:

- `explicit ThreadPool(std::size_t threads)`: start `threads` workers (at least 1).
- `template <class F> std::future<std::invoke_result_t<F>> submit(F f)`: queue `f` (a callable with no arguments) and return a future for its result. Tasks **start** in submission order. If `f` throws, the future rethrows the exception; the worker keeps going. `F` may return `void`, and may be move-only.
- `~ThreadPool()`: run every task already submitted, then stop and join the workers.

The grader checks results and exceptions, that `threads` tasks can run at the same time (each waits until all of them have started), that a one-thread pool runs tasks in order, that the destructor drains the queue, and queues 200 000 tiny tasks behind 4 busy workers, so removing tasks from the front of a `std::vector` is too slow. It compiles with `-fsanitize=thread`, so a data race fails too.

### Hints
- One mutex guards a `std::deque<std::function<void()>>` and a stop flag; workers wait on a condition variable for "queue not empty or stopping", and exit only when stopping **and** the queue is empty.
- `std::function` needs a copyable callable, but `std::packaged_task` is move-only: hold it in a `std::shared_ptr` and queue `[task] { (*task)(); }`.
- Keep the workers in a `std::vector<std::jthread>` declared **after** the mutex, queue and condition variable, so they are joined before those are destroyed. Set the stop flag and `notify_all` in the destructor.

### Starter
```cpp
#include <cstddef>
#include <future>
#include <type_traits>

class ThreadPool {
public:
    explicit ThreadPool(std::size_t threads) {}
    template <class F>
    std::future<std::invoke_result_t<F>> submit(F f) {
        return {};
    }
};
```

### Solution
```cpp
#include <condition_variable>
#include <cstddef>
#include <deque>
#include <functional>
#include <future>
#include <memory>
#include <mutex>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>

class ThreadPool {
public:
    explicit ThreadPool(std::size_t threads) {
        for (std::size_t i = 0; i < threads; ++i) workers_.emplace_back([this] { run(); });
    }
    ~ThreadPool() {
        {
            std::lock_guard lock(m_);
            stopping_ = true;
        }
        ready_.notify_all();
        workers_.clear();                            // join: each worker drains the queue first
    }
    ThreadPool(const ThreadPool&) = delete;
    ThreadPool& operator=(const ThreadPool&) = delete;

    template <class F>
    std::future<std::invoke_result_t<F>> submit(F f) {
        using R = std::invoke_result_t<F>;
        auto task = std::make_shared<std::packaged_task<R()>>(std::move(f));
        std::future<R> result = task->get_future();
        {
            std::lock_guard lock(m_);
            queue_.emplace_back([task] { (*task)(); });
        }
        ready_.notify_one();
        return result;
    }

private:
    void run() {
        while (true) {
            std::function<void()> job;
            {
                std::unique_lock lock(m_);
                ready_.wait(lock, [this] { return stopping_ || !queue_.empty(); });
                if (queue_.empty()) return;          // stopping and nothing left
                job = std::move(queue_.front());
                queue_.pop_front();
            }
            job();                                   // packaged_task stores any exception
        }
    }

    std::mutex m_;
    std::condition_variable ready_;
    std::deque<std::function<void()>> queue_;
    bool stopping_ = false;
    std::vector<std::jthread> workers_;              // last: joined before the rest is destroyed
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(threads, kind, n):
    if kind in ("squares", "backlog"):
        return sum(i * i for i in range(n))
    if kind == "together":
        return threads
    if kind == "throws":
        return ["boom", 7]
    if kind in ("drain", "void"):
        return n
    if kind == "order":
        return list(range(n))
    if kind == "move_only":
        return n * (n + 1) // 2
    raise ValueError(kind)


CASES = [
    [1, "squares", 10],
    [3, "squares", 1000],
    [2, "throws", 0],
    [1, "order", 50],
    [4, "void", 500],
    [3, "drain", 2000],
    [2, "move_only", 100],
    [2, "together", 0],
    [4, "together", 0],
    [8, "together", 0],
]


def cases():
    return [dict(zip(["threads", "kind", "n"], c)) for c in CASES] + [
        {"threads": 4, "kind": "backlog", "n": 200_000, "_name": "200k queued tasks on 4 workers"}]


def bench():
    return {"threads": 4, "kind": "squares", "n": 200_000}


def build():
    return Problem(slug="thread_pool", title="Build a thread pool with futures", difficulty="hard",
                   summary="thread pools, std::packaged_task, std::future, condition variables, std::jthread",
                   params=["threads", "kind", "n"], reference=reference, functional_cases=cases,
                   performance_case=bench)
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto threads = gym::as<long long>(args[0]);
        auto kind = gym::as<std::string>(args[1]);
        auto n = gym::as<long long>(args[2]);
        return gym::timed([&]() -> gym::Raw {
            if (kind == "squares") {
                std::vector<std::future<long long>> fs;
                ThreadPool pool(threads);
                for (long long i = 0; i < n; ++i) fs.push_back(pool.submit([i] { return i * i; }));
                long long sum = 0;
                for (auto& f : fs) sum += f.get();
                return gym::Raw{gym::dump(sum)};
            }
            if (kind == "backlog") {
                // every worker is held until all n tasks are queued, so the queue gets long
                std::mutex m;
                std::condition_variable cv;
                bool open = false;
                std::vector<std::future<long long>> fs;
                ThreadPool pool(threads);
                for (long long w = 0; w < threads; ++w)
                    pool.submit([&] { std::unique_lock lock(m); cv.wait(lock, [&] { return open; }); });
                for (long long i = 0; i < n; ++i) fs.push_back(pool.submit([i] { return i * i; }));
                {
                    std::lock_guard lock(m);
                    open = true;
                }
                cv.notify_all();
                long long sum = 0;
                for (auto& f : fs) sum += f.get();
                return gym::Raw{gym::dump(sum)};
            }
            if (kind == "together") {
                // each task waits (up to 2 s) until all `threads` tasks are running at once
                std::mutex m;
                std::condition_variable cv;
                long long arrived = 0;
                ThreadPool pool(threads);
                std::vector<std::future<bool>> fs;
                for (long long i = 0; i < threads; ++i) {
                    fs.push_back(pool.submit([&] {
                        std::unique_lock lock(m);
                        ++arrived;
                        cv.notify_all();
                        return cv.wait_for(lock, std::chrono::seconds(2), [&] { return arrived == threads; });
                    }));
                }
                long long ok = 0;
                for (auto& f : fs) ok += f.get();
                return gym::Raw{gym::dump(ok)};
            }
            if (kind == "throws") {
                ThreadPool pool(threads);
                auto bad = pool.submit([]() -> int { throw std::runtime_error("boom"); });
                auto good = pool.submit([] { return 7; });
                std::string message = "no exception";
                try {
                    bad.get();
                } catch (const std::runtime_error& e) {
                    message = e.what();
                }
                return gym::Raw{"[" + gym::dump(message) + "," + gym::dump(good.get()) + "]"};
            }
            if (kind == "order") {
                std::vector<long long> seen;                 // one worker: no race
                {
                    ThreadPool pool(threads);
                    for (long long i = 0; i < n; ++i) pool.submit([&seen, i] { seen.push_back(i); });
                }
                return gym::Raw{gym::dump(seen)};
            }
            if (kind == "void" || kind == "drain") {
                std::atomic<long long> count{0};
                {
                    ThreadPool pool(threads);
                    std::vector<std::future<void>> fs;
                    for (long long i = 0; i < n; ++i) {
                        auto f = pool.submit([&count] { count.fetch_add(1); });
                        if (kind == "void") fs.push_back(std::move(f));
                    }
                    for (auto& f : fs) f.get();
                    if (kind == "void") return gym::Raw{gym::dump(count.load())};
                }                                            // drain: the destructor runs the rest
                return gym::Raw{gym::dump(count.load())};
            }
            // move_only: a task that owns a unique_ptr
            ThreadPool pool(threads);
            std::vector<std::future<long long>> fs;
            for (long long i = 1; i <= n; ++i) {
                auto owned = std::make_unique<long long>(i);
                fs.push_back(pool.submit([p = std::move(owned)] { return *p; }));
            }
            long long sum = 0;
            for (auto& f : fs) sum += f.get();
            return gym::Raw{gym::dump(sum)};
        });
    });
}
```

### Editorial
The pool is a blocking queue of type-erased jobs plus workers that loop over it. `submit` turns any callable into a `std::packaged_task<R()>`, which owns the promise: running it stores the result or the exception, so a throwing task can't kill a worker. Because `std::function` must be copyable and a packaged task (or a lambda holding a `unique_ptr`) isn't, the task sits behind a `std::shared_ptr`; C++23's `std::move_only_function` removes that allocation. Shutdown is the subtle part: workers exit only when the stop flag is set **and** the queue is empty, so the destructor drains it, and the `jthread`s are declared last, so they are joined while the mutex and queue are still alive. A `std::vector` used as a queue costs O(n) per `erase(begin())`; with 200 000 tasks that is about 2 × 10¹⁰ element moves.

## Latches, barriers and semaphores
id: cpp_sync_primitives
minutes: 8
summary: C++20's coordination types: wait for N events with a latch, run phases in lockstep with a barrier, cap concurrency with a semaphore.
concepts: std::latch, std::barrier, std::counting_semaphore, RAII guards

```cpp
#include <atomic>
#include <barrier>
#include <cassert>
#include <iostream>
#include <latch>
#include <semaphore>
#include <thread>
#include <vector>

int main() {
    // latch: the main thread waits until 4 workers have loaded their shard
    std::latch loaded(4);
    std::vector<int> shard(4, 0);
    {
        std::vector<std::jthread> workers;
        for (int i = 0; i < 4; ++i) {
            workers.emplace_back([&, i] {
                shard[i] = (i + 1) * 100;           // each thread writes its own slot
                loaded.count_down();                // one-shot: a latch never resets
            });
        }
        loaded.wait();                              // all four counted down
        assert(shard[0] + shard[3] == 500);
    }

    // barrier: 3 threads do 2 phases in lockstep; the completion step runs once per phase
    int phases_done = 0;
    std::barrier sync(3, [&]() noexcept { ++phases_done; });
    {
        std::vector<std::jthread> team;
        for (int t = 0; t < 3; ++t) {
            team.emplace_back([&] {
                for (int phase = 0; phase < 2; ++phase) {
                    // ... work on this thread's part of the phase ...
                    sync.arrive_and_wait();         // nobody starts phase 2 until all finish phase 1
                }
            });
        }
    }
    assert(phases_done == 2);

    // semaphore: at most 2 of 6 threads inside the guarded section at once
    std::counting_semaphore<2> slots(2);
    std::atomic<int> inside{0}, peak{0};
    {
        std::vector<std::jthread> clients;
        for (int c = 0; c < 6; ++c) {
            clients.emplace_back([&] {
                slots.acquire();                    // blocks while both slots are taken
                int now = ++inside;
                int seen = peak.load();
                while (now > seen && !peak.compare_exchange_weak(seen, now)) {}
                --inside;
                slots.release();                    // always pair with acquire
            });
        }
    }
    assert(peak.load() <= 2);
    std::cout << phases_done << ' ' << (peak.load() <= 2) << '\n';
}
```

The program prints `2 1`.

C++20 added three coordination types to `<latch>`, `<barrier>` and `<semaphore>`, each simpler than a mutex plus a condition variable for its job.

A **`std::latch`** counts down from N once: `count_down()` from any thread, `wait()` blocks until zero, `arrive_and_wait()` does both. Use it to wait for N workers to be ready or done. A **`std::barrier`** is reusable: each phase, N threads call `arrive_and_wait()`, the optional completion function runs once (on one of them), and then all continue. It fits simulations and parallel algorithms that must finish one step everywhere before the next. The completion function must be `noexcept`.

A **`std::counting_semaphore<Max>`** holds a count of free slots: `acquire()` takes one or blocks, `release()` returns one, and `try_acquire_for(duration)` gives up after a timeout. It caps how many threads use a resource at once: database connections, GPU streams, outgoing requests. A semaphore has no owner, so an exception between `acquire` and `release` leaks a slot forever. Release it from a destructor: a small RAII guard whose constructor acquires and whose destructor releases.

## Cap concurrent calls with a semaphore
id: throttle
difficulty: medium
minutes: 20
concepts: std::counting_semaphore, RAII, exceptions, templates, concurrency limits

An API client must keep at most `limit` requests in flight, or the provider starts rejecting them. Implement `class Throttle`:

- `explicit Throttle(int limit)`: `limit` is between 1 and 64.
- `template <class F> auto run(F f) -> decltype(f())`: wait until fewer than `limit` calls are running, call `f()`, and return its result (it may be `void`). The slot is freed when `f` returns **or throws**; the exception reaches the caller.

`run` is called from many threads at once. The grader starts 3 × `limit` threads that each call `run` once; every `f` records how many calls are inside, then waits (up to 2 s) until all threads have called `run` and `limit` calls are inside together. The peak must be exactly `limit`: never more, and enough parallelism to reach it. It also checks `void` results, that a throwing call doesn't leak its slot, and that there is no data race (`-fsanitize=thread`).

### Hints
- `std::counting_semaphore<64> slots_{limit}`: `acquire()` before the call, `release()` after.
- Release in a destructor: `struct Guard { std::counting_semaphore<64>& s; ~Guard() { s.release(); } };` then `return f();` works for `void` too.

### Starter
```cpp
#include <semaphore>

class Throttle {
public:
    explicit Throttle(int limit) {}
    template <class F>
    auto run(F f) -> decltype(f()) {
        return f();
    }
};
```

### Solution
```cpp
#include <semaphore>

class Throttle {
public:
    explicit Throttle(int limit) : slots_(limit) {}
    template <class F>
    auto run(F f) -> decltype(f()) {
        slots_.acquire();
        Guard guard{slots_};                         // released on return and on throw
        return f();
    }

private:
    struct Guard {
        std::counting_semaphore<64>& s;
        ~Guard() { s.release(); }
    };
    std::counting_semaphore<64> slots_;
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(limit, kind):
    if kind == "peak":
        return [limit, 3 * limit]
    if kind == "throws":
        return ["timeout", limit]
    if kind == "void":
        return 5
    raise ValueError(kind)


CASES = [[1, "peak"], [2, "peak"], [3, "peak"], [8, "peak"], [1, "throws"], [3, "throws"], [2, "void"]]


def cases():
    return [dict(zip(["limit", "kind"], c)) for c in CASES]


def build():
    return Problem(slug="throttle", title="Cap concurrent calls with a semaphore", difficulty="medium",
                   summary="std::counting_semaphore, RAII, exceptions, templates, concurrency limits",
                   params=["limit", "kind"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: sanitize=thread
#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <mutex>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto limit = gym::as<int>(args[0]);
        auto kind = gym::as<std::string>(args[1]);
        return gym::timed([&]() -> gym::Raw {
            Throttle throttle(limit);
            if (kind == "void") {
                std::atomic<int> calls{0};
                for (int i = 0; i < 5; ++i) throttle.run([&] { ++calls; });
                return gym::Raw{gym::dump(calls.load())};
            }
            if (kind == "throws") {
                std::string message;
                for (int i = 0; i < limit + 2; ++i) {   // more throws than slots: a leak would deadlock
                    try {
                        throttle.run([]() -> int { throw std::runtime_error("timeout"); });
                    } catch (const std::runtime_error& e) {
                        message = e.what();
                    }
                }
                std::atomic<int> ok{0};
                {
                    std::vector<std::jthread> ts;
                    for (int i = 0; i < limit; ++i)
                        ts.emplace_back([&] { ok += throttle.run([] { return 1; }); });
                }
                return gym::Raw{"[" + gym::dump(message) + "," + gym::dump(ok.load()) + "]"};
            }
            // peak: 3 * limit threads. A call waits until every thread has called run() and
            // `limit` calls are inside, then lingers 10 ms, so extra admitted calls show up.
            std::mutex m;
            std::condition_variable cv;
            int total = 3 * limit, attempted = 0, inside = 0, peak = 0, done = 0;
            bool gave_up = false;
            {
                std::vector<std::jthread> ts;
                for (int i = 0; i < total; ++i) {
                    ts.emplace_back([&] {
                        {
                            std::lock_guard lock(m);
                            ++attempted;
                        }
                        cv.notify_all();
                        int r = throttle.run([&] {
                            std::unique_lock lock(m);
                            ++inside;
                            peak = std::max(peak, inside);
                            cv.notify_all();
                            bool full = cv.wait_for(lock, std::chrono::seconds(2), [&] {
                                return gave_up || (inside >= limit && attempted == total);
                            });
                            if (!full) gave_up = true;      // too few admitted: don't wait again
                            lock.unlock();
                            std::this_thread::sleep_for(std::chrono::milliseconds(10));
                            lock.lock();
                            --inside;
                            return 1;
                        });
                        std::lock_guard lock(m);
                        done += r;
                    });
                }
            }
            return gym::Raw{"[" + gym::dump(peak) + "," + gym::dump(done) + "]"};
        });
    });
}
```

### Editorial
A semaphore is the right shape for "at most N at once": unlike a mutex it has no owner and no limit of one, and unlike a condition variable it needs no separate counter. The bug to avoid is the leaked slot: `acquire(); auto r = f(); release(); return r;` never releases when `f` throws, and after `limit` failures every later call blocks forever. A guard object releases in its destructor on both paths, and `return f();` with a deduced return type works for `void` as well. The grader's waiting calls catch both mistakes: a throttle that admits too many raises the peak above `limit`, one that admits too few (a mutex, say) never reaches it. In the peak case every call lingers 10 ms once the throttle is full, long enough for a call admitted by mistake to show up in the peak, so the test takes about 30 ms.

## Coroutines: functions that pause
id: cpp_coroutines
minutes: 10
summary: What co_yield compiles into: a coroutine frame, a promise_type that decides what the function returns, and a handle that resumes it.
concepts: coroutines, co_yield, promise_type, coroutine_handle, lazy sequences

```cpp
#include <cassert>
#include <coroutine>
#include <iostream>
#include <utility>

// the smallest useful coroutine type: resume it by hand, read the last yielded value
class Counter {
public:
    struct promise_type {
        int current = 0;
        Counter get_return_object() {
            return Counter{std::coroutine_handle<promise_type>::from_promise(*this)};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }   // lazy: run nothing yet
        std::suspend_always final_suspend() noexcept { return {}; }     // keep the frame to read done()
        std::suspend_always yield_value(int v) noexcept {               // co_yield v lands here
            current = v;
            return {};                                                   // ...and pauses
        }
        void return_void() noexcept {}
        void unhandled_exception() { throw; }
    };

    explicit Counter(std::coroutine_handle<promise_type> h) : h_(h) {}
    Counter(Counter&& o) noexcept : h_(std::exchange(o.h_, {})) {}
    Counter(const Counter&) = delete;
    ~Counter() { if (h_) h_.destroy(); }                                // frees the frame

    bool next() {                                   // run until the next co_yield or the end
        h_.resume();
        return !h_.done();
    }
    int value() const { return h_.promise().current; }

private:
    std::coroutine_handle<promise_type> h_;
};

Counter evens(int limit, int& steps) {              // a coroutine: it contains co_yield
    for (int i = 0; i < limit; i += 2) {
        ++steps;
        co_yield i;                                 // pause here; locals survive in the frame
    }
}

int main() {
    int steps = 0;
    Counter c = evens(7, steps);
    assert(steps == 0);                             // lazy: the body hasn't started
    int sum = 0;
    while (c.next()) sum += c.value();
    assert(sum == 0 + 2 + 4 + 6 && steps == 4);

    Counter partial = evens(1000, steps);
    partial.next();
    partial.next();                                 // stop after two values
    std::cout << sum << ' ' << partial.value() << '\n';
}                                                   // ~Counter destroys the paused frame
```

The program prints `12 2`.

A function that uses `co_yield`, `co_await` or `co_return` is a **coroutine**. Calling it allocates a **frame** holding its parameters and locals, creates the `promise_type` declared inside the return type, and returns `get_return_object()` to the caller. Where the body runs is decided by the promise's answers: `initial_suspend` returning `std::suspend_always` makes the coroutine lazy, `yield_value` receives each `co_yield` value and suspends, `final_suspend` decides whether the frame survives the end of the body.

A `std::coroutine_handle<promise_type>` points at the frame: `resume()` runs to the next suspension point, `done()` says whether the body finished, `promise()` reaches the promise, and `destroy()` frees the frame. The return type owns the handle, like a `unique_ptr`: move-only, and its destructor calls `destroy()`. Destroying a paused frame runs the destructors of the locals that are alive, so abandoning `partial` after two values leaks nothing.

An exception inside the body goes to `unhandled_exception()`. Rethrowing there sends it out of `resume()`; storing `std::current_exception()` lets the caller rethrow it later. C++23 adds `std::generator<T>` with all of this built in; GCC 14 ships it, so on older compilers you write it yourself.

## Write a lazy generator type
id: generator
difficulty: hard
minutes: 35
concepts: coroutines, promise_type, coroutine_handle, iterators, exceptions

C++20 has coroutines but no generator type until C++23. Write `template <class T> class Generator` so that a coroutine can `co_yield` values of type `T` and callers can loop over them:

```cpp
Generator<int> count_up(int from, int to) {
    for (int i = from; i < to; ++i) co_yield i;
}
for (int x : count_up(1, 4)) total += x;           // 1 + 2 + 3
```

Requirements:

- **Lazy.** Creating the generator runs none of the body; `begin()` runs it up to the first `co_yield`.
- **Range-for.** `begin()` returns an iterator whose `operator*` gives the current value (`const T&`) and whose `operator++` resumes the body to the next `co_yield`. `end()` returns `std::default_sentinel_t`; the iterator equals it once the body has finished.
- **Ownership.** Move-only; the destructor destroys the coroutine frame, also when the loop stopped early, so locals in the paused body are destroyed. A moved-from generator owns nothing.
- **Exceptions.** If the body throws, the exception comes out of the `begin()` or `operator++` that resumed it.

The grader's coroutines yield `int`, `long long` and `std::string`, stop early from infinite sequences, move generators, throw from the body and sum two million values.

### Hints
- In `promise_type`: `initial_suspend` and `final_suspend` return `std::suspend_always`; `yield_value(T v)` stores `v` (a `std::optional<T>` works) and returns `std::suspend_always`; `unhandled_exception` stores `std::current_exception()`.
- After every `resume()`, rethrow a stored exception with `std::rethrow_exception`.
- The iterator holds the `std::coroutine_handle<promise_type>`; it is at the end when `handle.done()`.

### Starter
```cpp
#include <coroutine>
#include <iterator>

template <class T>
class Generator {
public:
    struct promise_type {
        Generator get_return_object() { return {}; }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(T) { return {}; }
        void return_void() {}
        void unhandled_exception() {}
    };
    struct iterator {
        const T& operator*() const { static T value{}; return value; }
        iterator& operator++() { return *this; }
        bool operator==(std::default_sentinel_t) const { return true; }
    };
    iterator begin() { return {}; }
    std::default_sentinel_t end() { return {}; }
};
```

### Solution
```cpp
#include <coroutine>
#include <exception>
#include <iterator>
#include <optional>
#include <utility>

template <class T>
class Generator {
public:
    struct promise_type {
        std::optional<T> current;
        std::exception_ptr error;

        Generator get_return_object() {
            return Generator{std::coroutine_handle<promise_type>::from_promise(*this)};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(T value) {
            current = std::move(value);
            return {};
        }
        void return_void() noexcept {}
        void unhandled_exception() noexcept { error = std::current_exception(); }
    };
    using handle = std::coroutine_handle<promise_type>;

    class iterator {
    public:
        explicit iterator(handle h) : h_(h) {}
        const T& operator*() const { return *h_.promise().current; }
        iterator& operator++() {
            step(h_);
            return *this;
        }
        void operator++(int) { ++*this; }
        bool operator==(std::default_sentinel_t) const { return !h_ || h_.done(); }

    private:
        handle h_;
    };

    explicit Generator(handle h) : h_(h) {}
    Generator(Generator&& other) noexcept : h_(std::exchange(other.h_, {})) {}
    Generator& operator=(Generator&& other) noexcept {
        if (this != &other) {
            if (h_) h_.destroy();
            h_ = std::exchange(other.h_, {});
        }
        return *this;
    }
    Generator(const Generator&) = delete;
    Generator& operator=(const Generator&) = delete;
    ~Generator() {
        if (h_) h_.destroy();
    }

    iterator begin() {
        if (h_) step(h_);
        return iterator{h_};
    }
    std::default_sentinel_t end() { return {}; }

private:
    static void step(handle h) {
        h.resume();
        if (h.promise().error) std::rethrow_exception(std::exchange(h.promise().error, nullptr));
    }
    handle h_;
};
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def fibs(n):
    a, b, out = 0, 1, []
    for _ in range(n):
        out.append(a)
        a, b = b, a + b
    return out


def reference(kind, n, text):
    if kind == "lazy":
        return [0, n * (n - 1) // 2, 1]
    if kind == "fib":
        return [fibs(n), 1, 0]
    if kind == "words":
        return text.split()
    if kind == "throws":
        return [list(range(n)), "disk error"]
    if kind == "move":
        return [n * (n - 1) // 2, True]
    raise ValueError(kind)


CASES = [
    ["lazy", 4, ""],
    ["lazy", 0, ""],
    ["fib", 1, ""],
    ["fib", 10, ""],
    ["fib", 90, ""],
    ["words", 0, "  ship the  fix today "],
    ["words", 0, ""],
    ["words", 0, "a b c d e f g h i j k l m n o p q r s t u v w x y z"],
    ["throws", 0, ""],
    ["throws", 3, ""],
    ["move", 100, ""],
]


def cases():
    return [dict(zip(["kind", "n", "text"], c)) for c in CASES] + [
        {"kind": "lazy", "n": 2_000_000, "text": "", "_name": "two million values"}]


def bench():
    return {"kind": "lazy", "n": 2_000_000, "text": ""}


def build():
    return Problem(slug="generator", title="Write a lazy generator type", difficulty="hard",
                   summary="coroutines, promise_type, coroutine_handle, iterators, exceptions",
                   params=["kind", "n", "text"], reference=reference, functional_cases=cases,
                   performance_case=bench)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <stdexcept>
#include <string>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

struct Probe {                                       // counts live frames that hold one
    int& alive;
    explicit Probe(int& a) : alive(a) { ++alive; }
    ~Probe() { --alive; }
};

Generator<long long> count_up(long long from, long long to, int& started) {
    ++started;
    for (long long i = from; i < to; ++i) co_yield i;
}

Generator<long long> fib(int& alive) {
    Probe probe(alive);
    long long a = 0, b = 1;
    while (true) {
        co_yield a;
        long long next = a + b;
        a = b;
        b = next;
    }
}

Generator<std::string> words(std::string text) {     // by value: the frame keeps its own copy
    std::string word;
    for (char c : text) {
        if (c != ' ') {
            word += c;
        } else if (!word.empty()) {
            co_yield word;
            word.clear();
        }
    }
    if (!word.empty()) co_yield word;
}

Generator<int> failing(int good) {
    for (int i = 0; i < good; ++i) co_yield i;
    throw std::runtime_error("disk error");
}

int main() {
    return gym::serve([](const gym::Json& args) {
        auto kind = gym::as<std::string>(args[0]);
        auto n = gym::as<long long>(args[1]);
        auto text = gym::as<std::string>(args[2]);
        return gym::timed([&]() -> gym::Raw {
            if (kind == "lazy") {
                int started = 0;
                auto g = count_up(0, n, started);
                int before = started;
                long long sum = 0;
                for (long long x : g) sum += x;
                return gym::Raw{"[" + gym::dump(before) + "," + gym::dump(sum) + "," + gym::dump(started) + "]"};
            }
            if (kind == "fib") {
                int alive = 0, during = -1;
                std::vector<long long> got;
                {
                    auto g = fib(alive);
                    for (long long x : g) {
                        got.push_back(x);
                        during = alive;
                        if (static_cast<long long>(got.size()) == n) break;
                    }
                }
                return gym::Raw{"[" + gym::dump(got) + "," + gym::dump(during) + "," + gym::dump(alive) + "]"};
            }
            if (kind == "words") {
                std::vector<std::string> got;
                auto g = words(text + "");                  // the argument is a temporary
                for (const std::string& w : g) got.push_back(w);
                return gym::Raw{gym::dump(got)};
            }
            if (kind == "throws") {
                std::vector<int> got;
                std::string message = "no exception";
                try {
                    for (int x : failing(static_cast<int>(n))) got.push_back(x);
                } catch (const std::runtime_error& e) {
                    message = e.what();
                }
                return gym::Raw{"[" + gym::dump(got) + "," + gym::dump(message) + "]"};
            }
            // move: iterate through a moved-to generator; the moved-from one must own nothing
            int started = 0;
            auto first = count_up(0, n, started);
            Generator<long long> second = std::move(first);
            long long sum = 0;
            for (long long x : second) sum += x;
            bool empty = first.begin() == first.end();
            return gym::Raw{"[" + gym::dump(sum) + "," + gym::dump(empty) + "]"};
        });
    });
}
```

### Editorial
The generator is three small pieces. The promise stores the last yielded value and any exception, and suspends at the start, at each `co_yield` and at the end. The iterator only resumes the handle and asks `done()`. The `Generator` owns the handle like a `unique_ptr`: move-only, destroy in the destructor, steal in the move. Destroying a suspended frame runs the destructors of its live locals, which is why `fib`'s probe count drops back to 0 when the loop breaks out of an infinite sequence. Storing the exception and rethrowing it after `resume()` puts it where the caller expects, at `begin()` or `++`. One lifetime trap remains outside your type: a coroutine that takes `std::string_view` or `const std::string&` keeps a reference to the caller's argument, which may be a temporary that dies before the body runs. `words` takes its text by value for that reason. C++23's `std::generator` follows the same design.

# 20 · Bits, compile time and performance
Bit manipulation with <bit>, work the compiler does before the program runs, and how to measure and speed up code.

## Bits, bytes and <bit>
id: cpp_bits
minutes: 9
summary: Bitwise operators, masks and shifts, fixed-width unsigned types, std::popcount and countr_zero, bitset, and byte order.
concepts: bitwise operators, masks, shifts, <bit>, popcount, countr_zero, bitset, endianness

```cpp
#include <bit>
#include <bitset>
#include <cassert>
#include <cstdint>
#include <iostream>

int main() {
    std::uint8_t flags = 0;
    constexpr std::uint8_t kRead = 1u << 0, kWrite = 1u << 1, kExec = 1u << 2;   // one bit each
    flags |= kRead | kWrite;                     // set
    flags &= ~kWrite;                            // clear
    flags ^= kExec;                              // toggle
    assert((flags & kRead) && !(flags & kWrite) && (flags & kExec));

    std::uint32_t rgb = 0xFF8800;                // hexadecimal literal
    std::uint8_t r = (rgb >> 16) & 0xFF, g = (rgb >> 8) & 0xFF, b = rgb & 0xFF;   // shift, then mask
    assert(r == 255 && g == 136 && b == 0);
    assert(0b1010'1010 == 170);                  // binary literal

    std::uint64_t used = 0b1011'0111;            // a bitmap of used slots
    assert(std::popcount(used) == 6);            // how many are set
    assert(std::countr_zero(~used) == 3);        // index of the lowest free slot
    assert(std::countr_one(used) == 3);
    assert(std::bit_width(1000u) == 10);         // bits needed: floor(log2) + 1
    assert(std::has_single_bit(64u) && std::bit_ceil(100u) == 128u);
    assert(std::rotl(std::uint8_t{0b1000'0001}, 1) == 0b0000'0011);

    std::bitset<16> mask("0000000011110000");    // fixed-size bit array with printing
    mask.set(0);
    assert(mask.count() == 5 && mask.test(4) && mask.to_ulong() == 0xF1);

    std::uint32_t x = 0x11223344;
    bool little = std::endian::native == std::endian::little;
    std::uint32_t swapped = (x >> 24) | ((x >> 8) & 0xFF00) | ((x << 8) & 0xFF0000) | (x << 24);
    assert(swapped == 0x44332211);
    std::cout << mask << ' ' << little << '\n';
}
```

On a typical x86 or ARM machine the program prints `0000000011110001 1`.

`&` (and), `|` (or), `^` (xor), `~` (not), `<<` and `>>` (shifts) work on the bits of integers. Use **unsigned** types for bit manipulation: `>>` on a negative number copies the sign bit in from the left, so `-8 >> 1` is `-4`, and before C++20 shifting a negative number left was undefined. Shifting by the width of the type or more (`1u << 32` on a 32-bit `unsigned`) is undefined in every version. Write `1ULL << 40` when you need 64 bits.

`<bit>` (C++20) has the operations CPUs do in one instruction: `std::popcount` counts set bits, `std::countr_zero` and `std::countl_zero` count trailing and leading zeros, `std::bit_width`, `std::bit_ceil`, `std::rotl`. They take unsigned types only. A 64-bit word used as a set of 64 flags, searched with `countr_zero`, is the core of allocators, schedulers and chess engines.

`std::bitset<N>` is a fixed-size bit array with `set`, `test`, `count` and string conversion. `std::vector<bool>` is a packed dynamic bit array whose elements are proxies, not `bool&`.

**Byte order.** Multi-byte integers are stored little-endian on x86 and most ARM systems, while network protocols use big-endian. Convert explicitly when reading or writing bytes (`std::byteswap` in C++23); never `memcpy` a struct straight onto the wire.

## Allocate slots from a bitmap
id: slot_bitmap
difficulty: hard
minutes: 25
concepts: bitmaps, std::countr_zero, uint64_t, two-level indexes

A connection server hands out slot numbers `0 .. n-1` and always reuses the **lowest** free slot, so the tables indexed by slot stay dense. Implement `class SlotMap`:

- `explicit SlotMap(int n)`: all `n` slots free (`1 ≤ n ≤ 2 000 000`).
- `int acquire()`: mark the lowest free slot used and return it, or `-1` if none is free.
- `void release(int slot)`: mark a used slot free. Releasing a free slot or an out-of-range number does nothing.
- `int free_count() const`.

The grader runs up to 3 million operations on 2 million slots, mostly on an almost full map, so a slot-by-slot scan times out and a word-by-word scan from slot 0 spends most of its time on full words.

### Hints
- Store one bit per slot in `std::vector<std::uint64_t> used_` (1 = used). The lowest free slot in word `w` is `std::countr_zero(~used_[w])`.
- Add a second level: one bit per word that is completely full, in `std::vector<std::uint64_t> full_`. Find the first word that isn't full with `countr_zero(~full_[k])`; that is 64 × 64 = 4096 slots per summary word.
- Keep both levels in sync: set a word's `full_` bit when it reaches all ones, clear it on any release. Bits past `n` in the last word must look used.

### Starter
```cpp
class SlotMap {
public:
    explicit SlotMap(int n) {}
    int acquire() { return -1; }
    void release(int slot) {}
    int free_count() const { return 0; }
};
```

### Solution
```cpp
#include <bit>
#include <cstdint>
#include <vector>

class SlotMap {
public:
    explicit SlotMap(int n) : n_(n), free_(n), used_((n + 63) / 64, 0), full_((used_.size() + 63) / 64, 0) {
        if (n % 64) used_.back() = ~0ULL << (n % 64);     // slots past n look used
        for (std::size_t w = 0; w < used_.size(); ++w) update(w);
        for (std::size_t k = used_.size(); k < full_.size() * 64; ++k) full_[k / 64] |= 1ULL << (k % 64);
    }

    int acquire() {
        for (std::size_t k = 0; k < full_.size(); ++k) {
            if (full_[k] == ~0ULL) continue;
            std::size_t w = k * 64 + std::countr_zero(~full_[k]);
            int bit = std::countr_zero(~used_[w]);
            used_[w] |= 1ULL << bit;
            update(w);
            --free_;
            return static_cast<int>(w * 64 + bit);
        }
        return -1;
    }

    void release(int slot) {
        if (slot < 0 || slot >= n_) return;
        std::size_t w = slot / 64;
        std::uint64_t m = 1ULL << (slot % 64);
        if (!(used_[w] & m)) return;
        used_[w] &= ~m;
        update(w);
        ++free_;
    }

    int free_count() const { return free_; }

private:
    void update(std::size_t w) {
        std::uint64_t m = 1ULL << (w % 64);
        if (used_[w] == ~0ULL) full_[w / 64] |= m;
        else full_[w / 64] &= ~m;
    }

    int n_, free_;
    std::vector<std::uint64_t> used_, full_;
};
```

### Files
```python file=problem.py
import heapq
import random

from gymkit.spec import Problem


def reference(n, ops):
    free = list(range(n))
    used = set()
    out = []
    for op in ops:
        if op[0] == "acquire":
            if free:
                s = heapq.heappop(free)
                used.add(s)
                out.append(s)
            else:
                out.append(-1)
        elif op[0] == "release":
            s = op[1]
            if s in used:
                used.discard(s)
                heapq.heappush(free, s)
        else:
            out.append(n - len(used))
    return out


def realistic(seed, n, k, fill):
    rng = random.Random(seed)
    ops, held, free = [], [], list(range(n))
    for _ in range(fill):
        ops.append(["acquire"])
        held.append(heapq.heappop(free))
    for _ in range(k):
        r = rng.random()
        if r < 0.5 and held:
            i = rng.randrange(len(held))
            held[i], held[-1] = held[-1], held[i]
            s = held.pop()
            heapq.heappush(free, s)
            ops.append(["release", s])
        elif r < 0.98:
            ops.append(["acquire"])
            if free:
                held.append(heapq.heappop(free))
        else:
            ops.append(["free"])
    return ops


def big(n=2_000_000, k=1_000_000):
    return {"n": n, "ops": realistic(5, n, k, n - 1000)}

CASES = [
        [3, [["acquire"], ["acquire"], ["acquire"], ["acquire"], ["free"], ["release", 1], ["free"], ["acquire"], ["acquire"]]],
        [1, [["release", 0], ["acquire"], ["release", 0], ["release", 0], ["acquire"], ["free"]]],
        [65, [["acquire"]] * 66 + [["release", 64], ["release", 63], ["release", -1], ["release", 65], ["acquire"], ["acquire"], ["acquire"], ["free"]]],
        [64, [["acquire"]] * 65 + [["free"]]],
        [4097, [["acquire"]] * 4097 + [["release", 4096], ["release", 70], ["acquire"], ["acquire"], ["acquire"]]],
]


def cases():
    return [dict(zip(['n', 'ops'], c)) for c in CASES] + [
        {"n": n, "ops": realistic(s, n, 400, f)} for s, (n, f) in enumerate([(10, 5), (130, 120), (5000, 4990), (64, 64)])] + [
        {**big(250_000, 150_000), "_name": "250k slots, 400k operations"}]


def build():
    return Problem(slug='slot_bitmap', title='Allocate slots from a bitmap', difficulty='hard',
                   summary='bitmaps, std::countr_zero, uint64_t, two-level indexes', params=['n', 'ops'],
                   reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto n = gym::as<int>(args[0]);
        auto ops = gym::as<gym::Json>(args[1]);
        std::vector<std::pair<char, int>> plan;
        for (const gym::Json& op : ops.items) {
            auto name = gym::as<std::string>(op.items[0]);
            plan.emplace_back(name[0], name == "release" ? gym::as<int>(op.items[1]) : 0);
        }
        return gym::timed([&] {
            SlotMap m(n);
            std::vector<int> out;
            for (auto [kind, arg] : plan) {
                if (kind == 'a') out.push_back(m.acquire());
                else if (kind == 'r') m.release(arg);
                else out.push_back(m.free_count());
            }
            return out;
        });
    });
}
```

### Editorial
A flat bitmap finds a free slot 64 at a time with one `countr_zero`, but on an almost full map it still walks thousands of full words per call. The summary level marks full words, so `acquire` skips 4096 slots per summary word and does two `countr_zero`s; for 2 million slots that's at most 489 summary words, and typically the first non-full one is found in a few steps. Padding the last word with ones means `countr_zero(~word)` can never return a slot past `n`. The same two-level (or three-level) bitmap is how the Linux kernel allocates file descriptors and process ids with the lowest-free rule.

## Compute at compile time
id: cpp_constexpr
minutes: 9
summary: constexpr functions and variables, consteval, static_assert, and building lookup tables before the program runs.
concepts: constexpr, consteval, static_assert, compile-time evaluation, lookup tables

```cpp
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string_view>

constexpr std::uint64_t fib(int n) {             // usable at compile time and at run time
    std::uint64_t a = 0, b = 1;
    for (int i = 0; i < n; ++i) { auto t = a + b; a = b; b = t; }
    return a;
}

constexpr std::array<std::uint8_t, 256> make_popcount_table() {   // a table built by the compiler
    std::array<std::uint8_t, 256> t{};
    for (int i = 0; i < 256; ++i) t[i] = static_cast<std::uint8_t>((i & 1) + t[i / 2]);
    return t;
}
constexpr auto kPopcount = make_popcount_table();   // stored in the binary, zero start-up cost

consteval std::size_t length(std::string_view s) { return s.size(); }   // compile time only

constexpr bool valid_symbol(std::string_view s) {
    if (s.empty() || s.size() > 8) return false;
    for (char c : s) if (c < 'A' || c > 'Z') return false;
    return true;
}

template <int N>
struct Fixed { std::array<int, N> data{}; };

int main(int argc, char**) {
    static_assert(fib(10) == 55);                 // checked by the compiler: a failing assert won't compile
    static_assert(kPopcount[255] == 8 && kPopcount[0b1011] == 3);
    static_assert(valid_symbol("AAPL") && !valid_symbol("aapl"));
    static_assert(length("hello") == 5);

    constexpr int n = fib(6);                     // a constant expression: usable as a template argument
    Fixed<n> f;
    static_assert(f.data.size() == 8);

    int runtime = argc + 4;                       // known only when the program runs: 5 with no arguments
    assert(fib(runtime) == 5);                    // the same function at run time
    std::cout << fib(90) << ' ' << int(kPopcount[0xF0]) << '\n';
}
```

The program prints `2880067194370816120 4`.

A `constexpr` function can run at compile time when its arguments are constants and the result is needed as a constant (in `static_assert`, an array size, a template argument, or to initialize a `constexpr` variable); otherwise it runs normally. Since C++20 it may contain loops, local variables, `std::array`, `std::string_view` operations and even temporary `std::vector`s and `std::string`s. `consteval` functions must run at compile time.

Uses that pay off:

- **Lookup tables** for CRCs, character classes or bit counts, computed by the compiler and stored in the binary.
- **Checking constants**: `static_assert` turns a wrong configuration value into a compile error.
- **Removing work from hot paths**: anything derived from constants is computed once, by the compiler.

Undefined behavior isn't allowed during constant evaluation, so a signed overflow or an out-of-bounds read inside a `constexpr` call in a `static_assert` is a compile error. That makes `static_assert` a free test for small functions. Compile-time evaluation has limits (steps, memory) and slows the build; keep tables to kilobytes.

## Build a CRC-32 table at compile time
id: crc_table
difficulty: medium
minutes: 18
concepts: constexpr, std::array, lookup tables, bit manipulation, string_view

Network protocols and file formats (zip, PNG, Ethernet) checksum data with CRC-32. Write:

- `constexpr std::array<std::uint32_t, 256> make_crc_table()`: for each byte value `i`, start with `c = i` and repeat 8 times: if `c & 1`, `c = 0xEDB88320 ^ (c >> 1)`, else `c >>= 1`. The table holds the results.
- `constexpr std::uint32_t crc32(std::string_view data)`: start with `c = 0xFFFFFFFF`; for each byte `b` (as `unsigned char`), `c = table[(c ^ b) & 0xFF] ^ (c >> 8)`; return `c ^ 0xFFFFFFFF`.

Both must be usable at compile time: the grader checks `static_assert(crc32("123456789") == 0xCBF43926)`. It also checksums 30 MB of data at run time, so build the table once (a `constexpr` variable), not per call.

### Hints
- `inline constexpr auto kTable = make_crc_table();` at namespace scope is computed by the compiler.
- Bytes in a `std::string_view` are `char`, which may be signed: convert each with `static_cast<unsigned char>(ch)` before mixing it into `c`.

### Starter
```cpp
#include <array>
#include <cstdint>
#include <string_view>

constexpr std::array<std::uint32_t, 256> make_crc_table() {
    return {};
}

constexpr std::uint32_t crc32(std::string_view data) {
    return 0;
}
```

### Solution
```cpp
#include <array>
#include <cstdint>
#include <string_view>

constexpr std::array<std::uint32_t, 256> make_crc_table() {
    std::array<std::uint32_t, 256> t{};
    for (std::uint32_t i = 0; i < 256; ++i) {
        std::uint32_t c = i;
        for (int k = 0; k < 8; ++k) c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
        t[i] = c;
    }
    return t;
}

inline constexpr auto kCrcTable = make_crc_table();

constexpr std::uint32_t crc32(std::string_view data) {
    std::uint32_t c = 0xFFFFFFFFu;
    for (char ch : data) c = kCrcTable[(c ^ static_cast<unsigned char>(ch)) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}
```

### Files
```python file=problem.py
import random
import zlib

from gymkit.spec import Problem


def reference(texts, repeat):
    return [zlib.crc32((t * repeat).encode()) for t in texts]


def big():
    rng = random.Random(1)
    return {"texts": ["".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789 ") for _ in range(1000))], "repeat": 30_000}

CASES = [
        [["123456789", "", "a", "The quick brown fox jumps over the lazy dog"], 1],
        [["café ünïcödé", "\u00ff\u00fe", "東京"], 1],
        [["abc"], 1000],
        [["\x00\x01\x7f"], 3],
]


def cases():
    return [dict(zip(['texts', 'repeat'], c)) for c in CASES] + [{**big(), "_name": "30 MB"}]


def build():
    return Problem(slug='crc_table', title='Build a CRC-32 table at compile time', difficulty='medium',
                   summary='constexpr, std::array, lookup tables, bit manipulation, string_view',
                   params=['texts', 'repeat'], reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

static_assert(make_crc_table()[1] == 0x77073096u, "make_crc_table must work at compile time");
static_assert(crc32("123456789") == 0xCBF43926u, "crc32 must work at compile time");

int main() {
    return gym::serve([](const gym::Json& args) {
        auto texts = gym::as<std::vector<std::string>>(args[0]);
        auto repeat = gym::as<long long>(args[1]);
        std::vector<std::string> data;
        for (const auto& t : texts) {
            std::string s;
            s.reserve(t.size() * repeat);
            for (long long i = 0; i < repeat; ++i) s += t;
            data.push_back(std::move(s));
        }
        return gym::timed([&] {
            std::vector<long long> out;
            for (const auto& s : data) out.push_back(crc32(s));
            return out;
        });
    });
}
```

### Editorial
The table turns 8 shift-and-xor steps per byte into one lookup, and building it with `constexpr` moves even that setup to the compiler: `kCrcTable` is 1 KB of constants in the binary. Because `crc32` is `constexpr` too, a checksum of a literal (a protocol magic, a test vector) can be checked with `static_assert`. The `unsigned char` conversion matters: a `char` above 127 is negative on x86, and `c ^ ch` would then sign-extend and flip the high 24 bits. Production code processes 4 or 8 bytes per step with larger tables ("slicing-by-8") or uses the CPU's CRC instructions, reaching several GB/s.

## Give containers their memory: std::pmr
id: cpp_pmr
minutes: 9
summary: Make a request's containers allocate from one buffer with a monotonic resource, and see where an allocation still escapes.
concepts: std::pmr, memory_resource, monotonic_buffer_resource, arena, allocators

```cpp
#include <array>
#include <cassert>
#include <cstddef>
#include <iostream>
#include <memory_resource>
#include <string>
#include <vector>

class Counting : public std::pmr::memory_resource {  // passes requests on and counts them
public:
    int calls = 0;

private:
    void* do_allocate(std::size_t bytes, std::size_t align) override {
        ++calls;
        return std::pmr::new_delete_resource()->allocate(bytes, align);
    }
    void do_deallocate(void* p, std::size_t bytes, std::size_t align) override {
        std::pmr::new_delete_resource()->deallocate(p, bytes, align);
    }
    bool do_is_equal(const memory_resource& o) const noexcept override { return this == &o; }
};

void fill(std::pmr::vector<std::pmr::string>& rows) {
    for (int i = 0; i < 50; ++i) rows.emplace_back("a row that is too long for the small-string buffer");
}

int main() {
    Counting heap;
    {
        std::pmr::vector<std::pmr::string> rows(&heap);   // the strings inside use &heap too
        fill(rows);
        assert(rows[0].get_allocator().resource() == &heap);
    }
    const int direct = heap.calls;                   // one per string, plus the vector's growth
    heap.calls = 0;
    {
        std::array<std::byte, 16 * 1024> buffer;
        std::pmr::monotonic_buffer_resource arena(buffer.data(), buffer.size(), &heap);
        std::pmr::vector<std::pmr::string> rows(&arena);
        fill(rows);                                  // served from the buffer
    }                                                // everything released at once
    std::cout << (direct > 50) << ' ' << heap.calls << '\n';
}
```

The program prints `1 0`.

A server handles a request, builds maps, strings and vectors, and throws them all away. With the default allocator each of them calls `malloc` and `free`. An **arena** exploits the shared lifetime: allocating means moving a pointer forward in a buffer, and freeing means resetting it once.

`std::pmr` (C++17) makes this a run-time choice. `std::pmr::vector<T>` is `std::vector<T>` with an allocator that holds a pointer to a **memory resource**:

- `monotonic_buffer_resource` is the arena. It never reuses memory until it is destroyed or `release()`d. When its buffer is full it asks its upstream resource for a bigger block.
- `unsynchronized_pool_resource` keeps free lists by size and reuses blocks. It fits long-lived containers with many insertions and removals on one thread; `synchronized_pool_resource` is the shared version.
- `null_memory_resource()` throws `std::bad_alloc` on every request. As an upstream it proves that your buffer is big enough.

A pmr container passes its resource on to elements that can use it, so the strings in `std::pmr::vector<std::pmr::string>` live in the arena too. Where allocations escape:

- **Plain element types.** In `std::pmr::vector<std::string>` the characters still come from `malloc`.
- **Temporaries.** `std::pmr::string(text)` without a resource uses the default one. Pass it: `std::pmr::string(text, memory)`.
- **Copies.** Copying a pmr container uses the default resource, not the source's. That is deliberate: the copy may outlive the arena.

The arena must outlive every container that uses it, and memory from an arena grows with the number of allocations, not with what is alive: a vector that grows step by step leaves all its old blocks behind. `reserve` first.

## Count words without touching the heap
id: arena_words
difficulty: hard
minutes: 25
concepts: std::pmr, monotonic_buffer_resource, unordered_map, string_view, allocation counting

A log pipeline finds the most frequent word of each message. It runs on every request, and `malloc` shows up at the top of the profile. Write

`Top top_word(std::string_view text, std::pmr::memory_resource* memory)`

- Words are separated by spaces. Upper and lower case letters (ASCII) are the same: `Error` and `ERROR` are one word.
- Return the count of the most frequent word and the position in `text` where it first occurs. Ties go to the word that occurs first. If there is no word, return `{0, 0}`.
- Allocate only from `memory`. The grader counts every call of the global `operator new` during the call and expects none.

`memory` has room for 64 bytes per character of `text` plus 64 KiB, and doesn't reuse what is freed.

### Hints
- Key: `std::pmr::string` with the lowercased word. Map: `std::pmr::unordered_map<std::pmr::string, Top> words(memory);`.
- Build the key with the resource, `std::pmr::string key(word, memory);`, then lowercase it in place.
- `try_emplace(std::move(key), Top{position, 0})` keeps the first position. Track the best entry after the scan, comparing the count first and then the position.
- Building a new key per word uses the arena up faster than needed. Clearing and refilling one key object, and letting the map copy it only for new words, uses less.

### Starter
```cpp
#include <cstddef>
#include <memory_resource>
#include <string_view>

struct Top {
    std::size_t position = 0;
    int count = 0;
};

Top top_word(std::string_view text, std::pmr::memory_resource* memory) {
    return {};
}
```

### Solution
```cpp
#include <cstddef>
#include <memory_resource>
#include <string>
#include <string_view>
#include <unordered_map>

struct Top {
    std::size_t position = 0;
    int count = 0;
};

Top top_word(std::string_view text, std::pmr::memory_resource* memory) {
    std::pmr::unordered_map<std::pmr::string, Top> words(memory);
    std::pmr::string key(memory);                    // reused for every word
    for (std::size_t at = 0; (at = text.find_first_not_of(' ', at)) != std::string_view::npos;) {
        const std::string_view word = text.substr(at, text.find(' ', at) - at);
        key.assign(word);
        for (char& c : key) if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
        ++words.try_emplace(key, Top{at, 0}).first->second.count;   // copies key only for a new word
        at += word.size();
    }
    Top best;
    for (const auto& [word, top] : words) {
        if (top.count > best.count || (top.count == best.count && top.position < best.position)) best = top;
    }
    return best;
}
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def reference(text):
    first, count, at = {}, {}, 0
    for piece in text.split(" "):
        if piece:
            word = piece.lower()
            first.setdefault(word, at)
            count[word] = count.get(word, 0) + 1
        at += len(piece) + 1
    if not count:
        return {"position": 0, "count": 0, "heap_calls": 0}
    word = min(count, key=lambda w: (-count[w], first[w]))
    return {"position": first[word], "count": count[word], "heap_calls": 0}


def message(n, distinct, seed):
    rng = random.Random(seed)
    names = [f"Service-With-A-Long-Name-{i}" for i in range(distinct)]
    return " ".join(rng.choice([str.upper, str.lower, str])(rng.choice(names)) for _ in range(n))


CASES = [
    "error Warning ERROR",
    "",
    "   ",
    "a b B a",
    "  leading  and   leading spaces ",
    "one",
    "ConnectionResetByPeerException x connectionresetbypeerexception",
    "b a a b c",
]


def cases():
    return [{"text": t} for t in CASES] + [
        {"text": message(2000, 40, 1)}, {"text": message(20_000, 15_000, 2), "_name": "20 000 words, many distinct"}]


def big(seed=0):
    return {"text": message(200_000, 500, seed)}


def build():
    return Problem(slug="arena_words", title="Count words without touching the heap", difficulty="hard",
                   summary="std::pmr, monotonic_buffer_resource, unordered_map, string_view, allocation counting",
                   params=["text"], reference=reference, functional_cases=cases, performance_case=big)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <cstdlib>
#include <new>
#include "gym_io.hpp"
#include "solution.cpp"

long long heap_calls = 0;

void* counted(std::size_t n, std::size_t align) {
    ++heap_calls;
    void* p = align <= alignof(std::max_align_t) ? std::malloc(n ? n : 1) : std::aligned_alloc(align, (n + align - 1) / align * align);
    if (!p) throw std::bad_alloc();
    return p;
}
void* operator new(std::size_t n) { return counted(n, 1); }
void* operator new[](std::size_t n) { return counted(n, 1); }
void* operator new(std::size_t n, std::align_val_t a) { return counted(n, static_cast<std::size_t>(a)); }
void* operator new[](std::size_t n, std::align_val_t a) { return counted(n, static_cast<std::size_t>(a)); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }
void operator delete(void* p, std::align_val_t) noexcept { std::free(p); }
void operator delete[](void* p, std::align_val_t) noexcept { std::free(p); }
void operator delete(void* p, std::size_t, std::align_val_t) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t, std::align_val_t) noexcept { std::free(p); }

int main() {
    return gym::serve([](const gym::Json& args) {
        auto text = gym::as<std::string>(args[0]);
        std::vector<std::byte> buffer(64 * text.size() + 64 * 1024);
        std::pmr::monotonic_buffer_resource arena(buffer.data(), buffer.size(), std::pmr::null_memory_resource());
        Top top;
        long long calls = 0;
        auto result = gym::timed([&] {
            long long before = heap_calls;
            top = top_word(text, &arena);
            calls = heap_calls - before;
            return 0;
        });
        result.json = "{\"position\":" + gym::dump(top.position) + ",\"count\":" + gym::dump(top.count) +
                      ",\"heap_calls\":" + gym::dump(calls) + "}";
        return result;
    });
}
```

### Editorial
Both containers get `memory`, and the map hands it on to the keys it stores, so nodes, buckets and characters all come from the arena. The places where the heap sneaks back in are the ones without a resource argument: `std::pmr::string key(word)`, a helper that returns `std::string`, or a `std::string` key in a pmr map.

`try_emplace(key, ...)` with an lvalue copies the key only when the word is new. One reused `key` therefore costs a few allocations in total, however long the text is. Creating a key for every word would leave each one's memory behind in the arena, which never reuses anything.

You could avoid owning strings altogether: a map keyed by `std::string_view` into `text`, with a hash and an equality that ignore case, stores no characters. That needs the custom hash from the containers chapter and is the faster version.

An arena isn't automatically faster than `malloc` for a few allocations. It wins when a request makes hundreds, because it skips the bookkeeping and the frees and keeps the request's data close together. Measure it on Bench before adopting it.

## Measure and speed up
id: cpp_performance
minutes: 10
summary: Optimization flags, timing with steady_clock, cache-friendly layouts, avoiding allocations and copies, and when to stop.
concepts: performance, -O2, benchmarking, cache, data layout, reserve, allocation

```cpp
#include <chrono>
#include <cstddef>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>

template <class F>
double ms(F&& f) {                               // time one call
    auto t0 = std::chrono::steady_clock::now();
    f();
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}

struct Particle { double x, y, z, vx, vy, vz; int id; char tag[20]; };   // 80 bytes each

int main() {
    const std::size_t n = 2000;
    std::vector<int> grid(n * n, 1);             // one contiguous block, row-major
    long long by_rows = 0, by_cols = 0;
    double t_rows = ms([&] { for (std::size_t r = 0; r < n; ++r) for (std::size_t c = 0; c < n; ++c) by_rows += grid[r * n + c]; });
    double t_cols = ms([&] { for (std::size_t c = 0; c < n; ++c) for (std::size_t r = 0; r < n; ++r) by_cols += grid[r * n + c]; });
    std::cerr << "rows " << t_rows << " ms, columns " << t_cols << " ms\n";   // columns: several times slower

    std::vector<Particle> aos(100000);           // array of structs: summing x drags 80 bytes per value
    std::vector<double> xs(100000, 1.0);         // struct of arrays: 8 bytes per value
    double t_aos = ms([&] { double s = 0; for (const auto& p : aos) s += p.x; aos[0].x = s; });
    double t_soa = ms([&] { xs[0] = std::accumulate(xs.begin(), xs.end(), 0.0); });
    std::cerr << "aos " << t_aos << " ms, soa " << t_soa << " ms\n";

    std::vector<std::string> names;
    names.reserve(1000);                         // one allocation instead of ~11 regrowths
    for (int i = 0; i < 1000; ++i) names.push_back("user" + std::to_string(i));
    std::size_t total = 0;
    for (const auto& s : names) total += s.size();   // const& : no copy per element

    std::cout << (by_rows == by_cols) << ' ' << total << '\n';
}
```

The program prints `1 6890`; the timings go to standard error and depend on the machine.

**Measure first, with optimizations on.** Debug builds (`-O0`) can be 10× slower and misleading; benchmark with `-O2` (and `-DNDEBUG` to drop asserts). Time with `steady_clock`, repeat the measurement, and make sure the compiler can't delete the work (use the result, as above). For anything serious use a profiler (`perf record` / `perf report` on Linux, Instruments on macOS) to find where the time actually goes, and Google Benchmark for micro-benchmarks.

**Memory access dominates.** A cache miss costs ~100 ns, an addition under 1 ns. Walk memory in the order it is laid out (rows of a row-major array), keep hot data contiguous (`std::vector` over `std::list` and maps of pointers), and store only the fields a hot loop reads together (struct of arrays).

**Allocate and copy less.** `reserve` when you know the size, pass large objects by `const&`, move instead of copying, reuse buffers across iterations, and prefer `std::string_view` and `std::span` for read-only access.

**Complexity first.** No micro-optimization rescues an O(n²) algorithm on a million items; the labs in this course have large cases for exactly that reason. Stop when it's fast enough for the requirement.

# 21 · C++14 to C++23 in practice
What each standard after C++11 added, and how it changes everyday code.

## What C++14 added
id: cpp14
minutes: 6
summary: Generic lambdas, init captures, make_unique, deduced return types, relaxed constexpr, digit separators and std::exchange.
concepts: C++14, generic lambdas, init capture, make_unique, auto return type

```cpp
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <utility>
#include <vector>

auto area(int w, int h) { return w * h; }           // return type deduced: int

constexpr int digit_sum(int n) {                    // loops and locals in constexpr
    int s = 0;
    while (n > 0) { s += n % 10; n /= 10; }
    return s;
}
static_assert(digit_sum(1'234) == 10);              // ' separates digits

int main() {
    auto twice = [](auto x) { return x + x; };      // generic lambda: a template operator()
    assert(twice(21) == 42 && twice(std::string("ab")) == "abab");

    auto buffer = std::make_unique<std::vector<int>>(1'000, 7);   // no naked new
    auto job = [data = std::move(buffer)] { return data->size(); };   // init capture: move in
    assert(!buffer && job() == 1'000);

    int state = 3;
    int old = std::exchange(state, 0b1010);         // set a new value, return the old one
    assert(old == 3 && state == 10);
    std::cout << area(4, 5) << ' ' << twice(1.5) << '\n';
}
```

The program prints `20 3`.

C++11 was the big modernization (move semantics, lambdas, `auto`, smart pointers, threads). C++14 finished it with small changes you use every day.

**Generic lambdas** take `auto` parameters, so one lambda works for every type that supports its body. **Init captures** create a new member in the closure, `[data = std::move(buffer)]`, which is how a lambda takes ownership of a move-only object. **`std::make_unique`** completes `make_shared`: with it, ordinary code never writes `new`.

Functions can deduce their **return type** from `return` statements (`auto area(...)`); keep it for short functions and templates where spelling the type out adds nothing. **`constexpr` functions** may contain loops, locals and several statements, so compile-time code looks like normal code. **Digit separators** (`1'000'000`) and **binary literals** (`0b1010`) make constants readable, and `std::exchange` replaces the temporary-variable dance in move constructors and state machines.

## What C++17 added
id: cpp17
minutes: 8
summary: Structured bindings, if with an initializer, if constexpr, fold expressions, class template argument deduction and inline variables.
concepts: C++17, structured bindings, if constexpr, fold expressions, CTAD

```cpp
#include <cassert>
#include <iostream>
#include <map>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

template <class... Ts>
auto sum_all(const Ts&... xs) { return (xs + ... + 0); }      // fold over a parameter pack

template <class T>
std::string describe(const T& x) {
    if constexpr (std::is_integral_v<T>) return "int " + std::to_string(x);   // other branch isn't compiled
    else return "text " + std::string(x);
}

template <class... Ts>
std::string describe_all(const Ts&... xs) {
    std::string out;
    ((out += describe(xs) + ";"), ...);              // comma fold: once per argument, in order
    return out;
}

struct Limits { static inline int max_users = 50; }; // inline variable: defined in the header

int main() {
    std::map<std::string, int> ports{{"http", 80}, {"https", 443}};
    for (const auto& [name, port] : ports) assert(port > 0 && !name.empty());   // structured bindings

    if (auto it = ports.find("ssh"); it == ports.end()) {   // if with an initializer: it's scoped here
        ports.emplace("ssh", 22);
    }
    std::pair p{2, 3.5};                             // CTAD: std::pair<int, double>
    std::vector v{1, 2, 3};                          // std::vector<int>

    assert(sum_all(1, 2, 3) == 6 && sum_all() == 0);
    assert(describe_all(7, "ok") == "int 7;text ok;");
    std::cout << ports.size() << ' ' << sum_all(p.first, v.back()) + Limits::max_users << '\n';
}
```

The program prints `3 55`.

**Structured bindings** unpack pairs, tuples, arrays and plain structs into names: `auto [name, port] = *it;`. **`if (init; condition)`** and `switch (init; value)` scope a helper variable to the statement that uses it.

**`if constexpr`** chooses a branch at compile time; the discarded branch isn't instantiated, so `std::to_string(x)` is never compiled for a string. It replaces most tag dispatch and `enable_if` tricks. **Fold expressions** apply an operator across a parameter pack: `(xs + ... + 0)` is a sum that also works for zero arguments, and the comma fold `(f(xs), ...)` calls `f` on each argument left to right.

**Class template argument deduction** lets `std::pair p{2, 3.5}` and `std::lock_guard lock(m)` drop the template arguments. **Inline variables** can be defined in a header without breaking the one-definition rule. The library side of C++17 is in chapter 13: `std::optional`, `std::variant`, `std::string_view`, `std::filesystem`, plus `std::any`, `std::apply` and `[[nodiscard]]`.

## Format a CSV row from any arguments
id: csv_row
difficulty: medium
minutes: 20
concepts: variadic templates, fold expressions, if constexpr, type traits, CSV

A logging library writes records as CSV lines. Write `template <class... Ts> std::string csv_row(const Ts&... fields)` that formats each argument and joins them with commas, following RFC 4180:

- Integers (any integral type except `bool`) in decimal: `-42`.
- `bool` as `true` or `false`.
- Text (`std::string`, `std::string_view`, `const char*`): as is, unless it contains a comma, a double quote, a newline or a carriage return. Then it is wrapped in double quotes, and every `"` inside is doubled: `say "hi", ok` becomes `"say ""hi"", ok"`. An empty string is an empty field.
- `std::optional<T>`: empty is written as nothing; otherwise the value, formatted by these rules.

No arguments give an empty string. `csv_row(7, std::string("web,1"), true, std::optional<int>{})` gives `7,"web,1",true,`.

### Hints
- Write `std::string field(const T& x)` with an `if constexpr` chain: `std::is_same_v<T, bool>` first (bool is integral), then `std::is_integral_v<T>`, then a check for `std::optional`, else treat it as text via `std::string_view(x)`.
- Detect `std::optional` with a small trait: `template <class T> struct is_optional : std::false_type {};` plus a specialization for `std::optional<U>`.
- Join with a comma fold: `((out += (first ? "" : ",") + field(fields), first = false), ...);`

### Starter
```cpp
#include <string>

template <class... Ts>
std::string csv_row(const Ts&... fields) {
    return "";
}
```

### Solution
```cpp
#include <optional>
#include <string>
#include <string_view>
#include <type_traits>

template <class T>
struct is_optional : std::false_type {};
template <class U>
struct is_optional<std::optional<U>> : std::true_type {};

inline std::string quote_if_needed(std::string_view s) {
    if (s.find_first_of(",\"\n\r") == std::string_view::npos) return std::string(s);
    std::string out = "\"";
    for (char c : s) {
        if (c == '"') out += '"';
        out += c;
    }
    return out + "\"";
}

template <class T>
std::string field(const T& x) {
    if constexpr (std::is_same_v<T, bool>) {
        return x ? "true" : "false";
    } else if constexpr (std::is_integral_v<T>) {
        return std::to_string(x);
    } else if constexpr (is_optional<T>::value) {
        return x ? field(*x) : std::string();
    } else {
        return quote_if_needed(std::string_view(x));
    }
}

template <class... Ts>
std::string csv_row(const Ts&... fields) {
    std::string out;
    bool first = true;
    ((out += (first ? "" : ",") + field(fields), first = false), ...);
    return out;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def field(x):
    if x is None:
        return ""
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        return str(x)
    if any(c in x for c in ',"\n\r'):
        return '"' + x.replace('"', '""') + '"'
    return x


def reference(shape, values):
    if shape == "widths":  # the harness passes the 64-bit extremes itself
        values = values[:2] + [-2**63, 2**64 - 1]
    return ",".join(field(v) for v in values)


CASES = [
    ["int_text_bool_opt", [7, "web,1", True, None]],
    ["int_text_bool_opt", [-42, 'say "hi", ok', False, 5]],
    ["int_text_bool_opt", [0, "", True, -1]],
    ["none", []],
    ["one_text", ["plain"]],
    ["one_text", ["line\nbreak"]],
    ["one_text", ["cr\rhere"]],
    ["one_text", ['"']],
    ["views", ["a", "b,c", "d"]],
    ["widths", [-128, 65535]],
    ["opt_text", ["x,y"]],
    ["opt_text", [None]],
    ["bools", [True, False]],
]


def cases():
    return [dict(zip(["shape", "values"], c)) for c in CASES]


def build():
    return Problem(slug="csv_row", title="Format a CSV row from any arguments", difficulty="medium",
                   summary="variadic templates, fold expressions, if constexpr, type traits, CSV",
                   params=["shape", "values"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <cstdint>
#include <limits>
#include <optional>
#include <string>
#include <string_view>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto shape = gym::as<std::string>(args[0]);
        const gym::Json& v = args[1];
        return gym::timed([&]() -> std::string {
            if (shape == "int_text_bool_opt") {
                std::optional<int> opt;
                if (v.items[3].type != gym::Json::Type::Null) opt = gym::as<int>(v.items[3]);
                return csv_row(gym::as<int>(v.items[0]), gym::as<std::string>(v.items[1]),
                               gym::as<bool>(v.items[2]), opt);
            }
            if (shape == "none") return csv_row();
            if (shape == "one_text") return csv_row(gym::as<std::string>(v.items[0]));
            if (shape == "views") {
                std::string middle = gym::as<std::string>(v.items[1]);
                std::string last = gym::as<std::string>(v.items[2]);
                return csv_row(gym::as<std::string>(v.items[0]).c_str(), std::string_view(middle), last);
            }
            if (shape == "widths") {
                return csv_row(static_cast<signed char>(gym::as<int>(v.items[0])),
                               static_cast<unsigned short>(gym::as<long long>(v.items[1])),
                               std::numeric_limits<long long>::min(), std::numeric_limits<std::uint64_t>::max());
            }
            if (shape == "opt_text") {
                std::optional<std::string> opt;
                if (v.items[0].type != gym::Json::Type::Null) opt = gym::as<std::string>(v.items[0]);
                return csv_row(opt);
            }
            return csv_row(true, false);
        });
    });
}
```

### Editorial
A variadic function template is instantiated once per combination of argument types, and `if constexpr` picks the formatting for each type at compile time, so a `std::string` never reaches `std::to_string` and an `int` never reaches `std::string_view`. Order matters: `bool` is an integral type, so test it first, and `signed char` prints as a number here because `std::to_string` takes integers, unlike `std::cout << c`, which prints a character. The comma fold `(expr, ...)` evaluates left to right, so fields come out in argument order. RFC 4180's quoting rule is what spreadsheets expect: quote a field that contains the separator, a quote or a line break, and double the quotes inside. The `widths` case checks the extremes, including `LLONG_MIN` and the largest `uint64_t`.

## What C++20 added
id: cpp20
minutes: 8
summary: The three-way comparison operator, designated initializers, consteval, std::span, starts_with and contains, std::bit_cast, plus where the big four (concepts, ranges, coroutines, modules) are covered.
concepts: C++20, operator<=>, designated initializers, consteval, std::span

```cpp
#include <bit>
#include <cassert>
#include <compare>
#include <cstdint>
#include <iostream>
#include <map>
#include <span>
#include <string>
#include <vector>

struct Version {
    int major = 0, minor = 0, patch = 0;
    auto operator<=>(const Version&) const = default;   // member by member, in order
    bool operator==(const Version&) const = default;
};

struct Options { int retries = 3; int timeout_ms = 1000; bool verbose = false; };

consteval int kib(int n) { return n * 1024; }        // must run at compile time

int total(std::span<const int> xs) {                 // any contiguous ints, no copy
    int s = 0;
    for (int x : xs) s += x;
    return s;
}

int main() {
    Version a{1, 4, 2}, b{1, 10, 0};
    assert(a < b && a != b && (a <=> b) == std::strong_ordering::less);

    Options o{.retries = 5, .verbose = true};        // named fields, in declaration order
    assert(o.timeout_ms == 1000);

    constexpr int buffer = kib(64);
    std::vector<int> v{1, 2, 3};
    int raw[] = {4, 5};
    assert(total(v) + total(raw) == 15);

    std::string path = "/api/v2/users";
    std::map<std::string, int> limits{{"users", 10}};
    assert(path.starts_with("/api") && limits.contains("users"));

    float f = 1.0f;
    auto bits = std::bit_cast<std::uint32_t>(f);     // reinterpret bytes without UB
    std::cout << buffer << ' ' << std::hex << bits << '\n';
}
```

The program prints `65536 3f800000`.

**`operator<=>`** (the spaceship) returns how two values compare: `std::strong_ordering` (`less`, `equal`, `greater`), `std::weak_ordering` when equivalent values can differ (case-insensitive text), or `std::partial_ordering` when some values are unordered (floating-point NaN). Defaulting it compares members in declaration order, and the compiler rewrites `<`, `<=`, `>`, `>=` in terms of it. Default `==` too: equality is often cheaper than ordering, so it isn't derived from `<=>`.

**Designated initializers** name the fields of an aggregate, in declaration order; the rest keep their defaults. **`consteval`** functions must be evaluated at compile time, where `constexpr` only may be. **`std::span<const T>`** takes any contiguous range without copying (chapter 14). **`starts_with`**, **`ends_with`** and **`contains`** remove common `find` boilerplate, and **`std::bit_cast`** reinterprets the bytes of a value without undefined behavior.

The four big C++20 features have their own lessons: concepts and ranges in chapter 14, coroutines and `std::jthread` with stop tokens in chapter 19. Modules (`import std;` in C++23) replace headers, but build-system support is still uneven, so this course keeps `#include`. `std::format` is C++20 as well; GCC ships it from version 13.

## Order endpoints with operator<=>
id: sort_records
difficulty: medium
minutes: 20
concepts: operator<=>, std::weak_ordering, defaulted comparisons, sorting

A load balancer keeps its backends sorted and deduplicated. Host names compare **case-insensitively** (DNS ignores case), so `API.example` and `api.example` are the same host. Write:

- `class Hostname`: constructible from `std::string` (`explicit Hostname(std::string)`), with `const std::string& str() const` returning the name as given, `operator<=>` returning `std::weak_ordering` that compares ASCII letters case-insensitively, and a matching `operator==`.
- `struct Endpoint { Hostname host; int port; std::string path; }` with **defaulted** `operator<=>` and `operator==`: by host, then port, then path (path is case-sensitive).

The grader sorts and deduplicates up to 20 000 endpoints with `std::sort` and `std::unique`, compares pairs, and checks that `Endpoint`'s `<=>` returns `std::weak_ordering`.

`{"b.io", 80, "/"}`, `{"A.io", 443, "/x"}`, `{"a.IO", 443, "/x"}` sort and deduplicate to `a.io:443/x`, `b.io:80/`.

### Hints
- Compare with `std::lexicographical_compare_three_way(a.begin(), a.end(), b.begin(), b.end(), cmp)`, where `cmp` lowers both chars with `std::tolower` on `unsigned char` and returns `lower_a <=> lower_b`. Convert the result to `std::weak_ordering`.
- Write `operator==` yourself in `Hostname`: compare the sizes, then the lowered characters. With both defined in `Hostname`, `= default` in `Endpoint` deduces `std::weak_ordering` for the whole struct.

### Starter
```cpp
#include <compare>
#include <string>

class Hostname {
public:
    explicit Hostname(std::string name) : name_(std::move(name)) {}
    const std::string& str() const { return name_; }
    std::weak_ordering operator<=>(const Hostname& other) const { return std::weak_ordering::equivalent; }
    bool operator==(const Hostname& other) const { return true; }

private:
    std::string name_;
};

struct Endpoint {
    Hostname host;
    int port;
    std::string path;
    std::weak_ordering operator<=>(const Endpoint&) const { return std::weak_ordering::equivalent; }
    bool operator==(const Endpoint&) const { return true; }
};
```

### Solution
```cpp
#include <algorithm>
#include <cctype>
#include <compare>
#include <string>
#include <utility>

class Hostname {
public:
    explicit Hostname(std::string name) : name_(std::move(name)) {}
    const std::string& str() const { return name_; }

    std::weak_ordering operator<=>(const Hostname& other) const {
        std::strong_ordering c = std::lexicographical_compare_three_way(
            name_.begin(), name_.end(), other.name_.begin(), other.name_.end(),
            [](char a, char b) { return lower(a) <=> lower(b); });
        return c;                                    // strong converts to weak
    }
    bool operator==(const Hostname& other) const {
        if (name_.size() != other.name_.size()) return false;
        for (std::size_t i = 0; i < name_.size(); ++i)
            if (lower(name_[i]) != lower(other.name_[i])) return false;
        return true;
    }

private:
    static int lower(char c) { return std::tolower(static_cast<unsigned char>(c)); }
    std::string name_;
};

struct Endpoint {
    Hostname host;
    int port;
    std::string path;
    auto operator<=>(const Endpoint&) const = default;   // weak_ordering, from Hostname
    bool operator==(const Endpoint&) const = default;
};
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


def key(e):
    return (e[0].lower(), e[1], e[2])


def reference(endpoints, pairs):
    seen, out = set(), []
    for e in sorted(endpoints, key=key):
        k = key(e)
        if k not in seen:
            seen.add(k)
            out.append(f"{k[0]}:{k[1]}{k[2]}")
    cmp = []
    for i, j in pairs:
        a, b = key(endpoints[i]), key(endpoints[j])
        cmp.append(-1 if a < b else (1 if a > b else 0))
    return [out, cmp, True]


def rand_case(seed, n, hosts, q):
    rng = random.Random(seed)
    names = ["".join(rng.choice("abcxyz.") for _ in range(rng.randrange(1, 6))) for _ in range(hosts)]
    eps = []
    for _ in range(n):
        name = "".join(c.upper() if rng.random() < 0.5 else c for c in rng.choice(names))
        eps.append([name, rng.choice([80, 443, 8080]), rng.choice(["/", "/x", "/X", "/api"])])
    pairs = [[rng.randrange(n), rng.randrange(n)] for _ in range(q)]
    return {"endpoints": eps, "pairs": pairs}


CASES = [
    [[["b.io", 80, "/"], ["A.io", 443, "/x"], ["a.IO", 443, "/x"]], [[1, 2], [0, 1], [1, 0]]],
    [[["a", 80, "/X"], ["A", 80, "/x"]], [[0, 1]]],
    [[["ab", 1, "/"], ["a", 2, "/"], ["AB", 0, "/"]], [[0, 1], [2, 0], [0, 0]]],
    [[["Z", 1, "/"], ["a", 1, "/"]], [[0, 1]]],
    [[["x", 1, "/"]], []],
]


def cases():
    return [dict(zip(["endpoints", "pairs"], c)) for c in CASES] + [rand_case(s, 40, 6, 20) for s in range(3)] + [
        {**rand_case(9, 20_000, 2000, 1000), "_name": "20k endpoints"}]


def build():
    return Problem(slug="sort_records", title="Order endpoints with operator<=>", difficulty="medium",
                   summary="operator<=>, std::weak_ordering, defaulted comparisons, sorting",
                   params=["endpoints", "pairs"], reference=reference, functional_cases=cases)
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include <algorithm>
#include <cctype>
#include <compare>
#include <string>
#include <tuple>
#include <type_traits>
#include <vector>
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        auto raw = gym::as<std::vector<std::tuple<std::string, int, std::string>>>(args[0]);
        auto pairs = gym::as<std::vector<std::pair<int, int>>>(args[1]);
        return gym::timed([&]() -> gym::Raw {
            std::vector<Endpoint> eps;
            for (auto& [h, port, path] : raw) {
                eps.push_back(Endpoint{Hostname(h), port, path});
                if (eps.back().host.str() != h) throw std::runtime_error("str() must return the name as given: " + h);
            }
            std::vector<int> cmp;
            for (auto [i, j] : pairs) {
                auto c = eps[i] <=> eps[j];
                cmp.push_back(c < 0 ? -1 : (c > 0 ? 1 : 0));
                if ((c == 0) != (eps[i] == eps[j])) cmp.back() = 99;   // == must agree with <=>
            }
            std::vector<Endpoint> sorted = eps;
            std::sort(sorted.begin(), sorted.end());
            sorted.erase(std::unique(sorted.begin(), sorted.end()), sorted.end());
            std::vector<std::string> out;
            for (const auto& e : sorted) {
                std::string h = e.host.str();
                for (char& c : h) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
                out.push_back(h + ":" + std::to_string(e.port) + e.path);
            }
            bool weak = std::is_same_v<decltype(eps[0] <=> eps[0]), std::weak_ordering>;
            return gym::Raw{"[" + gym::dump(out) + "," + gym::dump(cmp) + "," + gym::dump(weak) + "]"};
        });
    });
}
```

### Editorial
A defaulted `operator<=>` compares members in declaration order and returns the weakest category among them: `Hostname` gives `std::weak_ordering`, `int` and `std::string` give `std::strong_ordering`, so `Endpoint` is weak. That category is the honest answer: `A.io` and `a.io` are equivalent but not identical, so code must not assume that equal-comparing values are interchangeable (the deduplicated list may keep either spelling, which is why the grader prints names lowercased). `operator==` is never generated from a user-written `<=>`, because equality can usually stop early (different lengths); default or write both. `std::sort` and `std::unique` then work through the rewritten `<` and `==`. One trap: `std::tolower` on a negative `char` is undefined behavior, so cast to `unsigned char` first.

## What C++23 added
id: cpp23_tour
minutes: 9
summary: print, ranges::to, zip, enumerate, chunk, deducing this, and monadic optional, in one program for a recent compiler.
concepts: C++23, std::print, ranges::to, views::zip, views::enumerate, deducing this, if consteval

**Local experiment** · Save as `tour.cpp` and run `g++ -std=c++23 tour.cpp -o tour && ./tour` with GCC 14 or newer. Libraries add these features one by one; the program needs all of them.

```cpp
#include <algorithm>
#include <cassert>
#include <optional>
#include <print>
#include <ranges>
#include <string>
#include <utility>
#include <vector>

struct Config {
    std::string name = "api";
    template <class Self>
    auto&& get(this Self&& self) { return std::forward<Self>(self).name; }   // const and non-const in one
};

int main() {
    std::vector<std::string> hosts{"db", "web", "cache"};
    std::vector<int> load{70, 20, 45};

    for (auto [host, l] : std::views::zip(hosts, load)) l += static_cast<int>(host.size());   // walk two ranges together
    assert(load[0] == 72);

    std::string busiest;
    for (auto [i, l] : std::views::enumerate(load)) {
        if (l == std::ranges::max(load)) busiest = hosts[static_cast<std::size_t>(i)];
    }

    auto names = hosts | std::views::filter([](const auto& h) { return h.size() > 2; })
                       | std::ranges::to<std::vector>();         // a pipeline ends in a container
    assert(names.size() == 2);

    std::optional<int> port;
    int next = port.transform([](int p) { return p + 1; }).value_or(8080);   // no if needed

    Config config;
    config.get() = "edge";                           // Self is Config&: a mutable reference
    std::println("{} {} {} {}", busiest, names.size(), next, std::as_const(config).get());
}
```

The program prints `db 2 8080 edge`.

- **`std::print` and `std::println`** write formatted text directly.
- **Ranges are finished off.** `ranges::to<Container>` collects a view, `zip` walks several ranges, `enumerate` adds an index, `chunk(n)` and `slide(n)` group neighbours. The batch iterator you write in the iterators chapter is `views::chunk`.
- **Deducing `this`.** An explicit object parameter, `this Self&& self`, makes one member function serve const, non-const and rvalue objects. It also lets a lambda call itself: `[](this auto self, int n) -> int { return n < 2 ? n : self(n - 1) + self(n - 2); }`.
- **`std::optional` and `std::expected`** have `transform`, `and_then` and `or_else`, so a chain of steps that can fail needs no nested `if`s.
- **`std::flat_map`** keeps keys and values in sorted vectors: slower to insert, much faster to search and iterate. **`std::mdspan`** is a multi-dimensional view of a flat array, the standard form of the tile pointer and stride you used in the pointers chapter. Both need newer libraries than the program above.
- **`std::move_only_function`** stores callables that can't be copied, which `std::function` rejects.
- **`import std;`** replaces all standard includes with one module and compiles faster. Compilers and CMake still treat it as experimental.

To write code for several standards, test the feature and not the version: `#ifdef __cpp_lib_print` after `#include <version>`.

# 22 · C++26 by experiment
Packs, reflection and contracts, tried on a new compiler.

## Select a field at compile time
id: cpp26_pack
minutes: 8
summary: Run a C++26 pack-indexing example with a C++20 fallback.
concepts: C++26, pack indexing, feature detection

A parameter pack is a list of arguments of possibly different types. C++26 indexes it directly: `xs...[1]` is the second argument and `Ts...[1]` its type. Before C++26 you went through `std::tuple`.

**Local experiment** · Save as `field.cpp`. Compile with `c++ -std=c++20 field.cpp -o field && ./field`, then with `-std=c++26` (some compilers spell it `-std=c++2c`). The output says which path ran.

```cpp
#include <cassert>
#include <cstddef>
#include <iostream>
#include <tuple>

template<std::size_t I, class... Ts>
    requires (I < sizeof...(Ts))
constexpr auto field(Ts... xs) {
#if __cplusplus > 202302L && defined(__cpp_pack_indexing) && __cpp_pack_indexing >= 202311L
    return xs...[I];
#else
    return std::get<I>(std::tie(xs...));
#endif
}

int main() {
    static_assert(field<1>(7, -2.5, true) == -2.5);
    assert(field<0>(7, -2.5, true) == 7);
#if __cplusplus > 202302L && defined(__cpp_pack_indexing) && __cpp_pack_indexing >= 202311L
    std::cout << "pack indexing\n";
#else
    std::cout << "tuple fallback\n";
#endif
}
```

The preprocessor checks both the language mode and the feature-test macro: some compilers implement pack indexing as an extension in older modes, where `-pedantic-errors` rejects it. Change `field<1>` to `field<3>` and the `requires` clause rejects the call before either body is instantiated.

## Reflection and contracts
id: cpp26_contracts
minutes: 7
summary: Compile-time reflection versus runtime preconditions.
concepts: C++26, reflection, contracts

**Static reflection** lets code inspect declarations at compile time. `^^Reading` yields a `std::meta::info` describing the type, and a splice `[: info :]` turns it back into code. The practical use is generating serializers, comparison operators and schema checks from a struct's members, instead of maintaining them by hand next to every struct.

```cpp
#include <meta>
struct Reading { int channel; int value; };
constexpr auto info = ^^Reading;
using SameReading = [:info:];
```

**Contracts** state conditions on calls:

```cpp
double mean(double sum, int count)
    pre (count > 0)
{
    return sum / count;
}
```

A build chooses an evaluation semantic per contract: **ignore** (not checked), **observe** (report, then continue), **enforce** or **quick-enforce** (terminate). Because a contract may not be evaluated at all, it can't replace validation of external input, and its predicate must have no side effects the program relies on.

# 23 · Project · A limit order book
Price-time priority matching with O(log n) cancels.

## Design the book
id: book_design
minutes: 9
summary: Price-time priority, the containers that make every operation fast and the cancel index.
concepts: order books, std::map, std::list, unordered_map, iterator stability

A **limit order** says "buy up to `qty` at `price` or better". If it crosses the best opposite price, it trades immediately against resting orders; whatever remains rests on the book. A **market order** trades against the book at any price and the remainder is discarded. A **cancel** removes a resting order.

**Priority.** A buy matches the lowest ask first, a sell the highest bid. At the same price, the order that arrived first fills first (FIFO). Each fill trades at the **resting** order's price.

| Operation | Needs | Container |
|---|---|---|
| Best bid / best ask | ordered prices | `std::map<price, Level, std::greater<>>` for bids, `std::map<price, Level>` for asks: `begin()` is the best |
| FIFO within a price | queue with removal from the middle | `std::list<Resting>` per level |
| Cancel by id without scanning | where an order lives | `std::unordered_map<id, {side, price, list iterator}>` |

`std::list` and `std::map` iterators stay valid when other elements are inserted or erased, which is what makes storing an iterator in the index safe. A `std::vector` per level would invalidate them on every insert or erase.

Keep a running total quantity per level so that reporting the top of book is O(1). Every fill, rest and cancel updates it.

**Trace** (asks only): resting `S1` 5 @ 101, `S2` 3 @ 101, `S3` 4 @ 102. A limit buy `B9` 10 @ 101 fills 5 from `S1` and 3 from `S2` at 101, then stops: 102 is above its limit. The remaining 2 rest as the best bid at 101.

## Keep depth by price level
id: price_levels
difficulty: medium
minutes: 30
concepts: std::map, unordered_map, comparators, invariants

Before matching, a book has to keep its levels right. Implement `class Depth`, the resting side of an order book without matching:

- `bool add(long long id, char side, long long price, long long qty)`: rest an order (`side` is `'B'` or `'S'`). Return `false` and change nothing if `id` is already resting.
- `bool fill(long long id, long long qty)`: the order traded `qty`. Reduce it, or remove it if `qty` reaches or exceeds what is left. `false` if `id` isn't resting.
- `bool cancel(long long id)`: remove the order. `false` if it isn't resting.
- `best_bid()` / `best_ask()`: `{price, total quantity at that price}` for the highest bid and the lowest ask, or `{0, 0}`.

Bids and asks may cross here; nothing matches. Prices and quantities are positive. The grader runs up to 200 000 operations and reads both sides after each one, so no operation may scan the book.

With `add(1,'B',100,5)`, `add(2,'B',100,3)`, `add(3,'B',101,2)`, `fill(3,2)`: the best bid goes 100×5, 100×8, 101×2, then back to 100×8.

### Hints
- `std::map<long long, long long, std::greater<>>` keeps bids best-first; a plain `std::map` does the same for asks. `begin()` is the best level.
- Keep `id → {side, price, qty}` in an `std::unordered_map` so `fill` and `cancel` find their level directly.
- Erase a level when its total reaches 0, or `begin()` will report an empty price.

### Starter
```cpp
#include <utility>

class Depth {
public:
    bool add(long long id, char side, long long price, long long qty) { return false; }
    bool fill(long long id, long long qty) { return false; }
    bool cancel(long long id) { return false; }
    std::pair<long long, long long> best_bid() const { return {0, 0}; }
    std::pair<long long, long long> best_ask() const { return {0, 0}; }
};
```

### Solution
```cpp
#include <functional>
#include <map>
#include <unordered_map>
#include <utility>

class Depth {
public:
    bool add(long long id, char side, long long price, long long qty) {
        if (!orders_.emplace(id, Resting{side, price, qty}).second) return false;
        if (side == 'B') bids_[price] += qty; else asks_[price] += qty;
        return true;
    }

    bool fill(long long id, long long qty) { return reduce(id, qty); }
    bool cancel(long long id) { return reduce(id, -1); }

    std::pair<long long, long long> best_bid() const { return top(bids_); }
    std::pair<long long, long long> best_ask() const { return top(asks_); }

private:
    struct Resting { char side; long long price, qty; };

    template <class Levels>
    static std::pair<long long, long long> top(const Levels& levels) {
        if (levels.empty()) return {0, 0};
        return {levels.begin()->first, levels.begin()->second};
    }

    template <class Levels>
    static void take(Levels& levels, long long price, long long qty) {
        auto it = levels.find(price);
        it->second -= qty;
        if (it->second == 0) levels.erase(it);
    }

    // qty < 0 removes the whole order.
    bool reduce(long long id, long long qty) {
        auto it = orders_.find(id);
        if (it == orders_.end()) return false;
        Resting& r = it->second;
        long long q = (qty < 0 || qty > r.qty) ? r.qty : qty;
        if (r.side == 'B') take(bids_, r.price, q); else take(asks_, r.price, q);
        r.qty -= q;
        if (r.qty == 0) orders_.erase(it);
        return true;
    }

    std::map<long long, long long, std::greater<>> bids_;
    std::map<long long, long long> asks_;
    std::unordered_map<long long, Resting> orders_;
};
```

### Files
```python file=problem.py
import heapq
import random

from gymkit.spec import Problem


def reference(ops):
    orders, levels, out = {}, {"B": {}, "S": {}}, []
    heaps = {"B": [], "S": []}  # lazy: prices whose level is gone are skipped

    def top(side):
        lv, h = levels[side], heaps[side]
        while h and (-h[0] if side == "B" else h[0]) not in lv:
            heapq.heappop(h)
        if not h:
            return [0, 0]
        p = -h[0] if side == "B" else h[0]
        return [p, lv[p]]

    def reduce(oid, qty):
        if oid not in orders:
            return 0
        side, price, left = orders[oid]
        q = left if qty is None or qty > left else qty
        levels[side][price] -= q
        if levels[side][price] == 0:
            del levels[side][price]
        if left - q == 0:
            del orders[oid]
        else:
            orders[oid] = (side, price, left - q)
        return 1

    for op in ops:
        if op[0] == "add":
            _, oid, side, price, qty = op
            ok = int(oid not in orders)
            if ok:
                orders[oid] = (side, price, qty)
                if price not in levels[side]:
                    heapq.heappush(heaps[side], -price if side == "B" else price)
                levels[side][price] = levels[side].get(price, 0) + qty
        elif op[0] == "fill":
            ok = reduce(op[1], op[2])
        else:
            ok = reduce(op[1], None)
        out.append([ok, *top("B"), *top("S")])
    return out


def brute(ops):
    orders, out = {}, []
    for op in ops:
        ok = 1
        if op[0] == "add":
            if op[1] in orders:
                ok = 0
            else:
                orders[op[1]] = [op[2], op[3], op[4]]
        elif op[1] not in orders:
            ok = 0
        elif op[0] == "fill" and op[2] < orders[op[1]][2]:
            orders[op[1]][2] -= op[2]
        else:
            del orders[op[1]]
        row = [ok]
        for side, pick in (("B", max), ("S", min)):
            ps = [o[1] for o in orders.values() if o[0] == side]
            p = pick(ps) if ps else 0
            row += [p, sum(o[2] for o in orders.values() if o[0] == side and o[1] == p)]
        out.append(row)
    return out


def rand_ops(seed, n, ids=30, prices=(95, 106)):
    rng = random.Random(seed)
    ops = []
    for k in range(n):
        r = rng.random()
        oid = rng.randrange(ids) if ids else k
        if r < 0.55 or not ids:
            ops.append(["add", oid, rng.choice("BS"), rng.randrange(*prices), rng.randrange(1, 10)])
        elif r < 0.8:
            ops.append(["fill", oid, rng.randrange(1, 12)])
        else:
            ops.append(["cancel", oid])
    return ops


def big(seed, n=200_000):
    rng = random.Random(seed)
    ops, live = [], []
    for k in range(n):
        if rng.random() < 0.5 or not live:
            side = rng.choice("BS")
            price = rng.randrange(9_000, 10_000) if side == "B" else rng.randrange(10_000, 11_000)
            ops.append(["add", k, side, price, rng.randrange(1, 100)])
            live.append(k)
        else:
            i = rng.randrange(len(live))
            live[i], live[-1] = live[-1], live[i]
            oid = live.pop()
            ops.append(["cancel", oid] if rng.random() < 0.6 else ["fill", oid, 1000])
    return {"ops": ops}


def cases():
    fixed = [
        [],
        [["add", 1, "B", 100, 5], ["add", 2, "B", 100, 3], ["add", 3, "B", 101, 2], ["fill", 3, 2]],
        [["add", 1, "S", 100, 5], ["add", 1, "S", 99, 5], ["fill", 1, 2], ["fill", 1, 9], ["fill", 1, 1]],
        [["add", 1, "B", 100, 5], ["cancel", 1], ["cancel", 1], ["add", 1, "S", 98, 4]],
        [["add", 1, "B", 105, 5], ["add", 2, "S", 100, 5], ["cancel", 2], ["fill", 1, 5]],
        [["add", 1, "S", 100, 2], ["add", 2, "S", 100, 3], ["fill", 1, 2], ["add", 1, "S", 101, 1]],
    ]
    rand = [{"ops": rand_ops(s, 400), "_name": f"random {s}"} for s in range(6)]
    assert all(reference(c["ops"]) == brute(c["ops"]) for c in rand)
    return [{"ops": o} for o in fixed] + rand + [
        {**big(5, 50_000), "_name": "50k operations"}]


def build():
    return Problem(slug="price_levels", title="Keep depth by price level", difficulty="medium",
                   summary="std::map, unordered_map, comparators, invariants", params=["ops"], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 400})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        const gym::Json& ops = args[0];
        return gym::timed([&] {
            Depth book;
            std::vector<std::vector<long long>> out;
            out.reserve(ops.items.size());
            for (const gym::Json& op : ops.items) {
                auto name = gym::as<std::string>(op.items[0]);
                auto id = gym::as<long long>(op.items[1]);
                bool ok;
                if (name == "add") {
                    auto side = gym::as<std::string>(op.items[2]);
                    ok = book.add(id, side[0], gym::as<long long>(op.items[3]), gym::as<long long>(op.items[4]));
                } else if (name == "fill") {
                    ok = book.fill(id, gym::as<long long>(op.items[2]));
                } else {
                    ok = book.cancel(id);
                }
                auto bid = book.best_bid();
                auto ask = book.best_ask();
                out.push_back({ok ? 1LL : 0LL, bid.first, bid.second, ask.first, ask.second});
            }
            return out;
        });
    });
}
```

### Editorial
Three invariants carry the whole order book: each level's total equals the sum of its resting orders, no level with total 0 is in a map, and every resting id is in the index exactly once. `add`, `fill` and `cancel` each update all three. Every operation is O(log L) for L price levels, and the top of book is `begin()`.

The comparator is part of the map's type, so bids and asks are two different types. The `top` and `take` templates are written once for both, which is the pattern the matching engine uses for its matching loop.

A frequent bug: `fill` with more than the remaining quantity. Subtracting the requested amount from the level instead of the order's remaining amount leaves the level total too low, and eventually negative.

## Match orders level by level
id: cpp_book_matching
minutes: 8
summary: A matching loop over a sorted map of FIFO levels, with an id index of list iterators for O(1) cancel.
concepts: std::map, std::list, iterators, matching loop, cancel index

```cpp
#include <algorithm>
#include <cassert>
#include <functional>
#include <iostream>
#include <iterator>
#include <list>
#include <map>
#include <unordered_map>
#include <vector>

struct Resting { long long id, qty; };
using Level = std::list<Resting>;

std::map<long long, Level> asks;                    // lowest price first
struct Where { long long price; Level::iterator it; };
std::unordered_map<long long, Where> index;

void rest_ask(long long id, long long price, long long qty) {
    Level& level = asks[price];
    level.push_back({id, qty});
    index[id] = {price, std::prev(level.end())};    // list iterators stay valid
}

// buy up to qty at limit or better; returns the quantity bought
long long buy(long long qty, long long limit, std::vector<long long>& makers) {
    long long done = 0;
    while (qty > 0 && !asks.empty() && asks.begin()->first <= limit) {
        auto level = asks.begin();
        Resting& maker = level->second.front();     // oldest order at the best price
        long long q = std::min(qty, maker.qty);
        maker.qty -= q;
        qty -= q;
        done += q;
        makers.push_back(maker.id);
        if (maker.qty == 0) {
            index.erase(maker.id);
            level->second.pop_front();
            if (level->second.empty()) asks.erase(level);   // no empty levels
        }
    }
    return done;
}

bool cancel(long long id) {
    auto found = index.find(id);
    if (found == index.end()) return false;
    auto level = asks.find(found->second.price);
    level->second.erase(found->second.it);          // O(1) inside the level
    if (level->second.empty()) asks.erase(level);
    index.erase(found);
    return true;
}

int main() {
    rest_ask(1, 101, 5);
    rest_ask(2, 100, 3);
    rest_ask(3, 100, 4);
    assert(cancel(3) && !cancel(3));
    std::vector<long long> makers;
    assert(buy(6, 101, makers) == 6);               // 3 at 100 from order 2, then 3 at 101 from order 1
    assert((makers == std::vector<long long>{2, 1}));
    assert(asks.size() == 1 && asks.begin()->second.front().qty == 2 && index.size() == 1);
    std::cout << asks.begin()->first << ' ' << makers.size() << '\n';
}
```

The program prints `101 2`.

The matching loop takes the best level (`asks.begin()`), trades with the oldest order there, and repeats while the incoming order has quantity left and the prices still cross. Each fill takes the minimum of the two quantities. A maker that reaches zero leaves its level and the index; a level that becomes empty leaves the map, so `begin()` is always a real price.

The id index stores the price and a `std::list` iterator. Erasing other list elements and inserting into the map don't invalidate it, so `cancel` finds the order in O(1) and removes it in O(1) plus the map lookup. Erase from the index whenever an order leaves the book for any reason, filled or cancelled. A stale entry would point at an erased node.

The bid side is the mirror image: `std::map<long long, Level, std::greater<>>` puts the highest price first, and a sell crosses while the bid is at or above its limit.

## Match orders with price-time priority
id: order_book
difficulty: hard
minutes: 60
concepts: order books, std::map, std::list, unordered_map, templates

Implement `class OrderBook`:

- `bool limit(long long id, char side, long long price, long long qty, std::vector<Fill>& fills)`: side is `'B'` or `'S'`. If `id` is already resting, do nothing and return `false`. Otherwise match against the opposite side while prices cross, append one `Fill{taker, maker, price, qty}` per match in order, rest any remainder and return `true`.
- `void market(long long id, char side, long long qty, std::vector<Fill>& fills)`: match at any price; discard the remainder. Market ids never rest.
- `bool cancel(long long id)`: remove the resting order; `false` if there is none.
- `std::pair<long long, long long> best_bid() const` and `best_ask() const`: the best price and the total resting quantity at it, or `{0, 0}`.

After a fill empties a resting order, it is gone: its id can be reused. Prices and quantities are positive. The grader replays up to 300 000 operations and reads the top of book after each one, so cancels and top-of-book reads must not scan.

### Hints
- Write the matching loop once as a template over the opposite side's map: `begin()` is the best price for either comparator.
- Erase a level from the map as soon as its list is empty, so `begin()` is always a live price.
- Update the id index on every rest, full fill and cancel.

### Starter
```cpp
#include <utility>
#include <vector>

struct Fill {
    long long taker, maker, price, qty;
};

class OrderBook {
public:
    bool limit(long long id, char side, long long price, long long qty, std::vector<Fill>& fills) { return true; }
    void market(long long id, char side, long long qty, std::vector<Fill>& fills) {}
    bool cancel(long long id) { return false; }
    std::pair<long long, long long> best_bid() const { return {0, 0}; }
    std::pair<long long, long long> best_ask() const { return {0, 0}; }
};
```

### Solution
```cpp
#include <algorithm>
#include <climits>
#include <functional>
#include <iterator>
#include <list>
#include <map>
#include <unordered_map>
#include <utility>
#include <vector>

struct Fill {
    long long taker, maker, price, qty;
};

class OrderBook {
    struct Resting { long long id, qty; };
    struct Level { std::list<Resting> queue; long long total = 0; };
    struct Where { char side; long long price; std::list<Resting>::iterator it; };

    std::map<long long, Level, std::greater<long long>> bids_;
    std::map<long long, Level> asks_;
    std::unordered_map<long long, Where> index_;

    template <class Book>
    long long take(Book& book, long long id, bool buying, long long limit, long long qty, std::vector<Fill>& fills) {
        while (qty > 0 && !book.empty()) {
            auto level = book.begin();
            long long price = level->first;
            if (buying ? price > limit : price < limit) break;
            auto& queue = level->second.queue;
            while (qty > 0 && !queue.empty()) {
                Resting& maker = queue.front();
                long long traded = std::min(qty, maker.qty);
                fills.push_back({id, maker.id, price, traded});
                qty -= traded;
                maker.qty -= traded;
                level->second.total -= traded;
                if (maker.qty == 0) {
                    index_.erase(maker.id);
                    queue.pop_front();
                }
            }
            if (queue.empty()) book.erase(level);
        }
        return qty;
    }

    template <class Book>
    void rest(Book& book, long long id, char side, long long price, long long qty) {
        Level& level = book[price];
        level.queue.push_back({id, qty});
        level.total += qty;
        index_[id] = {side, price, std::prev(level.queue.end())};
    }

    template <class Book>
    void remove(Book& book, const Where& where) {
        auto level = book.find(where.price);
        level->second.total -= where.it->qty;
        level->second.queue.erase(where.it);
        if (level->second.queue.empty()) book.erase(level);
    }

    template <class Book>
    static std::pair<long long, long long> top(const Book& book) {
        if (book.empty()) return {0, 0};
        return {book.begin()->first, book.begin()->second.total};
    }

public:
    bool limit(long long id, char side, long long price, long long qty, std::vector<Fill>& fills) {
        if (index_.count(id)) return false;
        if (side == 'B') {
            long long left = take(asks_, id, true, price, qty, fills);
            if (left > 0) rest(bids_, id, side, price, left);
        } else {
            long long left = take(bids_, id, false, price, qty, fills);
            if (left > 0) rest(asks_, id, side, price, left);
        }
        return true;
    }

    void market(long long id, char side, long long qty, std::vector<Fill>& fills) {
        if (side == 'B') take(asks_, id, true, LLONG_MAX, qty, fills);
        else take(bids_, id, false, LLONG_MIN, qty, fills);
    }

    bool cancel(long long id) {
        auto it = index_.find(id);
        if (it == index_.end()) return false;
        Where where = it->second;
        index_.erase(it);
        if (where.side == 'B') remove(bids_, where);
        else remove(asks_, where);
        return true;
    }

    std::pair<long long, long long> best_bid() const { return top(bids_); }
    std::pair<long long, long long> best_ask() const { return top(asks_); }
};
```

### Files
```python file=problem.py
import heapq
import random
from collections import deque

from gymkit.spec import Problem


def reference(ops):
    levels = {"B": {}, "S": {}}
    heaps = {"B": [], "S": []}
    orders = {}

    def best(side):
        h, lv = heaps[side], levels[side]
        while h:
            p = -h[0] if side == "B" else h[0]
            if p in lv and lv[p][1] > 0:
                return p
            heapq.heappop(h)
            if p in lv and lv[p][1] == 0:
                del lv[p]
        return None

    def take(tid, side, limit, qty, fills):
        opp = "S" if side == "B" else "B"
        while qty > 0:
            p = best(opp)
            if p is None or (limit is not None and (p > limit if side == "B" else p < limit)):
                break
            level = levels[opp][p]
            dq = level[0]
            while qty > 0 and dq:
                rec = dq[0]
                if orders.get(rec[3]) is not rec:
                    dq.popleft()
                    continue
                f = min(qty, rec[2])
                fills.append([tid, rec[3], p, f])
                qty -= f
                rec[2] -= f
                level[1] -= f
                if rec[2] == 0:
                    dq.popleft()
                    del orders[rec[3]]
            if level[1] == 0:
                del levels[opp][p]
        return qty

    def top(side):
        p = best(side)
        return (0, 0) if p is None else (p, levels[side][p][1])

    out = []
    for op in ops:
        fills, ok = [], 1
        if op[0] == "limit":
            _, oid, side, price, qty = op
            if oid in orders:
                ok = 0
            else:
                left = take(oid, side, price, qty, fills)
                if left:
                    lv = levels[side]
                    if price not in lv:
                        lv[price] = [deque(), 0]
                        heapq.heappush(heaps[side], -price if side == "B" else price)
                    rec = [side, price, left, oid]
                    lv[price][0].append(rec)
                    lv[price][1] += left
                    orders[oid] = rec
        elif op[0] == "market":
            _, oid, side, qty = op
            take(oid, side, None, qty, fills)
        else:
            rec = orders.pop(op[1], None)
            if rec is None:
                ok = 0
            else:
                levels[rec[0]][rec[1]][1] -= rec[2]
        row = [ok, len(fills)]
        for f in fills:
            row += f
        row += [*top("B"), *top("S")]
        out.append(row)
    return out


def rand_ops(seed, n, ids=40, spread=(95, 106), deep=False):
    rng = random.Random(seed)
    ops, live = [], []
    for k in range(n):
        r = rng.random()
        if r < 0.6:
            oid = rng.randrange(ids) if ids else k
            side = rng.choice("BS")
            lo, hi = spread
            price = rng.randrange(lo, hi)
            if deep:
                price = rng.randrange(lo, (lo + hi) // 2) if side == "B" else rng.randrange((lo + hi) // 2, hi)
            ops.append(["limit", oid, side, price, rng.randrange(1, 20)])
            live.append(oid)
        elif r < 0.7:
            ops.append(["market", rng.randrange(10**6), rng.choice("BS"), rng.randrange(1, 40)])
        else:
            ops.append(["cancel", rng.choice(live) if live and rng.random() < 0.9 else -1])
    return ops


def big(seed, n=300_000):
    return {"ops": rand_ops(seed, n, ids=0, spread=(9_000, 11_000), deep=True)}


def cases():
    fixed = [
        [],
        [["limit", 1, "S", 101, 5], ["limit", 2, "S", 101, 3], ["limit", 3, "S", 102, 4], ["limit", 9, "B", 101, 10]],
        [["limit", 1, "B", 100, 5], ["limit", 1, "B", 99, 5], ["cancel", 1], ["cancel", 1], ["limit", 1, "B", 99, 5]],
        [["limit", 1, "S", 100, 5], ["market", 7, "B", 3], ["market", 8, "B", 10], ["market", 9, "S", 1]],
        [["limit", 1, "B", 100, 5], ["limit", 2, "B", 100, 5], ["cancel", 1], ["limit", 1, "B", 100, 5],
         ["market", 3, "S", 7]],
        [["limit", 1, "B", 100, 5], ["limit", 2, "S", 99, 2], ["limit", 3, "S", 100, 10], ["limit", 4, "B", 105, 20]],
        [["limit", 5, "S", 10, 1], ["limit", 6, "B", 10, 1], ["limit", 5, "B", 9, 2], ["limit", 6, "S", 11, 2]],
        [["cancel", 42], ["market", 1, "S", 5]],
    ]
    return [{"ops": o} for o in fixed] + [{"ops": rand_ops(s, 300), "_name": f"random {s}"} for s in range(20)] + [
        {**big(5, 50_000), "_name": "50k operations"}]


def build():
    return Problem(slug="order_book", title="Match orders with price-time priority", difficulty="hard",
                   summary="order books, std::map, std::list, unordered_map, templates", params=["ops"],
                   reference=reference, functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 800})
```
```cpp file=cpp/harness.cpp
// gymkit: check=leaks
#include "gym_io.hpp"
#include "solution.cpp"

int main() {
    return gym::serve([](const gym::Json& args) {
        const gym::Json& ops = args[0];
        return gym::timed([&] {
            OrderBook book;
            std::vector<std::vector<long long>> out;
            std::vector<Fill> fills;
            for (const gym::Json& op : ops.items) {
                auto name = gym::as<std::string>(op.items[0]);
                fills.clear();
                long long ok = 1;
                if (name == "limit") {
                    ok = book.limit(gym::as<long long>(op.items[1]), gym::as<std::string>(op.items[2])[0],
                                    gym::as<long long>(op.items[3]), gym::as<long long>(op.items[4]), fills);
                } else if (name == "market") {
                    book.market(gym::as<long long>(op.items[1]), gym::as<std::string>(op.items[2])[0],
                                gym::as<long long>(op.items[3]), fills);
                } else {
                    ok = book.cancel(gym::as<long long>(op.items[1]));
                }
                std::vector<long long> row{ok, static_cast<long long>(fills.size())};
                for (const Fill& f : fills) row.insert(row.end(), {f.taker, f.maker, f.price, f.qty});
                auto [bid, bid_qty] = book.best_bid();
                auto [ask, ask_qty] = book.best_ask();
                row.insert(row.end(), {bid, bid_qty, ask, ask_qty});
                out.push_back(std::move(row));
            }
            return out;
        });
    });
}
```

### Editorial
The matching loop is the same for both sides once you notice that each side's map is ordered best-first: `std::greater` for bids, the default `std::less` for asks. A template over the map type removes the duplicated code; the only difference left is the direction of the price check.

Costs per operation: finding the best level is O(1) (`begin()`), creating a level O(log L) for L price levels, each fill O(1), a cancel O(1) on average through the index plus an O(log L) `find` on the level map, so O(log L) in total. Storing the level's map iterator in the index as well would make the cancel O(1) on average. The total quantity per level makes the top of book O(1).

What the tests catch:

- **Stale index entries.** When a fill exhausts a resting order, erase it from the index; otherwise its id can't be reused and a later cancel touches a dead iterator.
- **Empty levels left in the map.** `begin()` then points at a price with nothing to trade, and the reported best bid is wrong.
- **Trading at the taker's price.** Fills happen at the resting price: a buy at 105 that sweeps a 99 ask pays 99.
- **Iterator invalidation.** Storing `std::vector` indices or iterators in the index breaks as soon as anything ahead of the order is removed. `std::list` iterators survive other insertions and erasures.

Real engines replace `std::list` with an intrusive list in a preallocated pool and the price map with an array indexed by tick, because allocation and pointer chasing dominate at this point. The structure stays the same.

```cpp
#include <algorithm>
#include <climits>
#include <functional>
#include <iterator>
#include <list>
#include <map>
#include <unordered_map>
#include <utility>
#include <vector>

struct Fill {
    long long taker, maker, price, qty;
};

class OrderBook {
    struct Resting { long long id, qty; };
    struct Level { std::list<Resting> queue; long long total = 0; };
    struct Where { char side; long long price; std::list<Resting>::iterator it; };

    std::map<long long, Level, std::greater<long long>> bids_;
    std::map<long long, Level> asks_;
    std::unordered_map<long long, Where> index_;

    template <class Book>
    long long take(Book& book, long long id, bool buying, long long limit, long long qty, std::vector<Fill>& fills) {
        while (qty > 0 && !book.empty()) {
            auto level = book.begin();
            long long price = level->first;
            if (buying ? price > limit : price < limit) break;
            auto& queue = level->second.queue;
            while (qty > 0 && !queue.empty()) {
                Resting& maker = queue.front();
                long long traded = std::min(qty, maker.qty);
                fills.push_back({id, maker.id, price, traded});
                qty -= traded;
                maker.qty -= traded;
                level->second.total -= traded;
                if (maker.qty == 0) {
                    index_.erase(maker.id);
                    queue.pop_front();
                }
            }
            if (queue.empty()) book.erase(level);
        }
        return qty;
    }

    template <class Book>
    void rest(Book& book, long long id, char side, long long price, long long qty) {
        Level& level = book[price];
        level.queue.push_back({id, qty});
        level.total += qty;
        index_[id] = {side, price, std::prev(level.queue.end())};
    }

    template <class Book>
    void remove(Book& book, const Where& where) {
        auto level = book.find(where.price);
        level->second.total -= where.it->qty;
        level->second.queue.erase(where.it);
        if (level->second.queue.empty()) book.erase(level);
    }

    template <class Book>
    static std::pair<long long, long long> top(const Book& book) {
        if (book.empty()) return {0, 0};
        return {book.begin()->first, book.begin()->second.total};
    }

public:
    bool limit(long long id, char side, long long price, long long qty, std::vector<Fill>& fills) {
        if (index_.count(id)) return false;
        if (side == 'B') {
            long long left = take(asks_, id, true, price, qty, fills);
            if (left > 0) rest(bids_, id, side, price, left);
        } else {
            long long left = take(bids_, id, false, price, qty, fills);
            if (left > 0) rest(asks_, id, side, price, left);
        }
        return true;
    }

    void market(long long id, char side, long long qty, std::vector<Fill>& fills) {
        if (side == 'B') take(asks_, id, true, LLONG_MAX, qty, fills);
        else take(bids_, id, false, LLONG_MIN, qty, fills);
    }

    bool cancel(long long id) {
        auto it = index_.find(id);
        if (it == index_.end()) return false;
        Where where = it->second;
        index_.erase(it);
        if (where.side == 'B') remove(bids_, where);
        else remove(asks_, where);
        return true;
    }

    std::pair<long long, long long> best_bid() const { return top(bids_); }
    std::pair<long long, long long> best_ask() const { return top(asks_); }
};
```
