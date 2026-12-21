---
id: cpp
title: Modern C++
publish: upload
langs: cpp
gpu: false
order: 2.4
---

Modern C++ for engineers who can already read it. You build pieces of a trading gateway: a ring buffer that holds move-only orders without leaking, a FIX message parser that never copies a byte, a rolling VWAP and a price-time-priority order book with O(log n) cancels. Lessons cover what changed from C++11 to C++26 and which of those changes prevent real bugs. Labs are graded on lifetimes, object counts, overflow and large inputs.

The board compiles labs as C++20 with g++. Lessons on C++23 and C++26 include local experiments for newer toolchains.

- [cppreference compiler support](https://en.cppreference.com/w/cpp/compiler_support): When each feature arrived and which compilers implement it.
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines): Resource management (R), functions (F), concurrency (CP).
- [Feature-test macros](https://en.cppreference.com/w/cpp/feature_test): Detect a feature instead of a version number.
- [FIX Trading Community standards](https://www.fixtrading.org/standards/): The message format behind the parsing lab.

# 1 · Values, references and lifetimes
C++ lets you hold a reference to something that is already gone. Know the four ways it happens.

## Where references dangle
id: cpp_lifetimes
minutes: 9
summary: Parameter passing, and four ways a reference outlives its object.
concepts: references, lifetimes, iterator invalidation, lambdas

Pass cheap types (`int`, `double`, small structs, `std::string_view`, `std::span`) by value. Pass large types you only read by `const T&`. Pass by value and `std::move` when the function keeps its own copy:

```cpp
class Session {
    std::string user_;
public:
    explicit Session(std::string user) : user_(std::move(user)) {}   // one copy or one move, never two
};
```

A reference or pointer never extends the life of what it refers to (the one exception, a `const T&` bound directly to a temporary, applies only to that local). The four common ways to dangle:

1. **Returning a reference to a local.** `const std::string& name() { std::string s = ...; return s; }` Compilers warn; treat the warning as an error.
2. **A view of a temporary.** `std::string_view v = make_symbol();` The `std::string` dies at the semicolon. Same for `std::span` over a temporary vector.
3. **Container growth.** `push_back`, `emplace_back`, `insert` and `reserve` may reallocate a `std::vector`. Every pointer, reference and iterator into it is invalid afterwards. `std::deque` keeps references to elements valid on `push_back`/`push_front`, but not iterators. `std::list` and `std::map` never move their elements.
4. **A lambda that captures by reference and runs later.** `[&]` in a callback stored for later captures locals that are gone by the time it runs. Capture by value or move ownership in with an init-capture (C++14): `[buf = std::move(buf)]`.

```cpp
std::vector<Order> book;
Order& best = book.front();
book.push_back(incoming);   // may reallocate
best.qty -= 1;              // undefined behavior if it did
```

Build with `-Wall -Wextra -fsanitize=address,undefined` while developing. AddressSanitizer reports this at the faulty line.

## Spot the dangling capture
id: capture_check
difficulty: medium
minutes: 3
concepts: lambdas, lifetimes

```cpp
std::function<bool(int)> make_filter(int limit) {
    return ...;
}
```

The returned callback runs tomorrow. Which return expression causes undefined behavior when it runs?

### Choices
- [ ] `[limit](int x) { return x > limit; }`
- [x] `[&limit](int x) { return x > limit; }`
- [ ] `[cut = limit + 1](int x) { return x >= cut; }`
- [ ] `[=](int x) { return x > limit; }`

### Explanation
`limit` is a parameter, destroyed when `make_filter` returns. The reference capture keeps a reference to it. The other three copy the integer into the closure.

## Which line is undefined?
id: invalidation
difficulty: medium
minutes: 3
concepts: iterator invalidation, containers

```cpp
std::vector<int> v = {1, 2, 3};      // capacity 3
int* p = &v[0];
std::map<int, int> m = {{1, 1}};
int* q = &m[1];
v.push_back(4);                      // A
m[2] = 2;                            // B
std::cout << *q;                     // C
std::cout << *p;                     // D
```

Which line has undefined behavior?

### Choices
- [ ] C
- [x] D
- [ ] Both C and D
- [ ] Neither

### Explanation
Pushing past capacity reallocates the vector, so `p` points into freed memory. A `std::map` node never moves, so `q` stays valid after the insert.

# 2 · RAII and move semantics
Every resource has exactly one owner, and the owner's destructor releases it.

## Ownership you can't forget to release
id: cpp_raii
minutes: 10
summary: RAII, unique_ptr, the rule of zero, noexcept moves and moved-from objects.
concepts: RAII, unique_ptr, move semantics, noexcept, optional

RAII ties a resource to an object's lifetime. A `std::vector` frees its buffer, a `std::unique_ptr` deletes its object, a `std::lock_guard` unlocks, a `std::fstream` closes, all in destructors, which also run during exception unwinding.

**Rule of zero.** If every member manages itself (`std::vector`, `std::unique_ptr`, `std::string`, `std::optional`), declare no destructor, copy or move operations. The compiler-generated ones are correct. Write them by hand only in the class that owns a raw resource, and then write all five.

**Move semantics.** A move constructor steals the source's resources and leaves the source valid but unspecified. Standard types document what's left: a moved-from `unique_ptr` is null, a moved-from `std::vector` is in practice empty. Don't read a moved-from object except to assign to it or destroy it.

**`noexcept` matters.** When a `std::vector` grows, it moves the old elements into the new buffer only if the move constructor is `noexcept` (or the type can't be copied). Otherwise it copies them, to keep its strong exception guarantee. A missing `noexcept` on a hand-written move constructor silently turns every reallocation into a deep copy.

```cpp
struct Buffer {
    Buffer(Buffer&& other) noexcept : data_(std::exchange(other.data_, nullptr)), n_(std::exchange(other.n_, 0)) {}
    ...
};
```

**Storage for types with no default constructor.** `std::vector<T> v(n)` default-constructs n objects. For a fixed set of slots that may be empty, use `std::vector<std::optional<T>>`: `emplace` constructs in place, `reset` destroys, and the slot knows whether it holds an object. Raw `alignas(T) std::byte[]` storage with placement new is the lower-level version, and needs all five special members written by hand.

## Why the copies?
id: noexcept_move
difficulty: medium
minutes: 3
concepts: noexcept, vector growth

A profile shows `Order(const Order&)` called millions of times while a `std::vector<Order>` grows by `push_back(std::move(o))`. `Order` has a user-written move constructor. What's the most likely cause?

### Choices
- [ ] `push_back` always copies its argument.
- [x] The move constructor isn't marked `noexcept`, so reallocation copies the existing elements.
- [ ] `std::move` doesn't work on class types.
- [ ] The vector's allocator doesn't support moves.

### Explanation
`std::vector` uses `std::move_if_noexcept` during reallocation. A throwing move could leave both buffers half-built, so it copies instead. Mark the move constructor `noexcept`, or follow the rule of zero and let the compiler generate it.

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
                        out.push_back(view[gym::as<std::size_t>(op.items[1])].id);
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

# 3 · C++17: views and vocabulary types
`string_view`, `optional`, `variant` and `from_chars` let a parser describe its results precisely and copy nothing.

## Describe results with types
id: cpp17_vocab
minutes: 9
summary: string_view, optional, variant with visit, structured bindings and from_chars.
concepts: C++17, string_view, optional, variant, from_chars

`std::string_view` is a pointer and a length. `substr`, `find` and `remove_prefix` on a view allocate nothing. The caller keeps the characters alive. A view isn't null-terminated, so don't pass `.data()` to a C function that expects one.

`std::optional<T>` is "a T or nothing". It replaces sentinels like `-1` that collide with real values.

`std::variant<A, B>` is "exactly one of these". A parser that returns either fields or an error reason:

```cpp
enum class ParseError { syntax, checksum };
using Fields = std::vector<std::pair<int, std::string_view>>;

std::variant<Fields, ParseError> parse(std::string_view msg);

auto r = parse(msg);
if (auto* fields = std::get_if<Fields>(&r)) {
    for (const auto& [tag, value] : *fields) handle(tag, value);   // structured binding, C++17
} else {
    reject(std::get<ParseError>(r));
}
```

`std::from_chars` (in `<charconv>`) parses numbers from a `[first, last)` range with no locale, no allocation and no exceptions. It reports where it stopped, so check that it consumed the whole field:

```cpp
int tag = 0;
auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), tag);
bool ok = ec == std::errc() && end == s.data() + s.size();
```

It doesn't skip whitespace or accept `+`. For signed types it **does** accept a leading `-`. `std::stoi` by contrast skips leading whitespace, ignores trailing garbage and throws.

## Spot the expired view
id: view_lifetime
difficulty: medium
minutes: 3
concepts: string_view, lifetimes

`std::string_view symbol(std::string_view msg)` returns a view into its argument. Which call leaves `s` dangling before the next statement?

### Choices
- [ ] `auto s = symbol("55=AAPL|");`
- [x] `auto s = symbol(std::string("55=AAPL|"));`
- [ ] `std::string m = "55=AAPL|"; auto s = symbol(m);` with `m` still in scope
- [ ] `static const std::string m = "55=AAPL|"; auto s = symbol(m);`

### Explanation
The temporary `std::string` is destroyed at the end of the full expression. A string literal has static storage duration, and the named strings outlive `s`.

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

# 4 · C++20: concepts, spans and ranges
State a template's requirements at its boundary, borrow contiguous data with a size, and compose lazy pipelines.

## Constrain, borrow, compose
id: cpp20_concepts
minutes: 9
summary: Concepts and requires, std::span, and lazy range adapters.
concepts: C++20, concepts, span, ranges, views

A **concept** names what a template needs. The error appears at the call site, not 40 lines deep in the instantiation:

```cpp
template <class P>
concept PricePolicy = requires(const P& p, long long ticks) {
    { p.accept(ticks) } -> std::same_as<bool>;
};

long long count(std::span<const long long> prices, const PricePolicy auto& policy);
```

A concept checks syntax (the expression compiles, with this result type), not meaning. `{ e } -> std::same_as<bool>` is exact; `std::convertible_to<bool>` would accept an `int`.

`std::span<const T>` is a pointer and a length over contiguous memory. A `std::vector`, `std::array` or C array converts to it. Like `string_view`, it doesn't own anything, and it dangles when the vector reallocates.

**Ranges** compose lazily:

```cpp
auto big_fills = fills
    | std::views::filter([](const Fill& f) { return f.qty >= 1000; })
    | std::views::transform(&Fill::price)
    | std::views::take(5);
```

Nothing runs until you iterate. `take(5)` stops after five survivors, so the filter runs only as far as needed. Adapters hold references to `fills` and to anything the lambdas capture by reference. `views::filter` caches its first position, so iterate a filter view through a non-`const` reference, and don't reuse it after the underlying container changes.

`std::views::reverse` walks a bidirectional range backwards, which is how you read the most recent trades first.

## Will the concept accept it?
id: concept_check
difficulty: medium
minutes: 3
concepts: C++20, concepts

`PricePolicy` requires `{ p.accept(ticks) } -> std::same_as<bool>` for `const P& p` and `long long ticks`. Which member declaration satisfies it?

### Choices
- [ ] `int accept(long long) const;`
- [ ] `bool accept(long long);`
- [x] `bool accept(long long) const;`
- [ ] `std::optional<bool> accept(long long) const;`

### Explanation
`same_as<bool>` is exact, so `int` and `std::optional<bool>` fail even though both convert to `bool` in an `if`. A non-`const` member can't be called through `const P&`.

## Take, then filter
id: ranges_take
difficulty: easy
minutes: 2
concepts: C++20, ranges

```cpp
std::vector<int> qty = {50, 1200, 10, 3000, 4000};
int total = 0;
for (int q : qty | std::views::take(3) | std::views::filter([](int q) { return q >= 1000; }))
    total += q;
```

What is `total`?

### Answer
- 1200

### Explanation
`take(3)` keeps 50, 1200 and 10 before the filter runs, so only 1200 survives. With the adapters swapped, the answer would be 1200 + 3000 + 4000 = 8200.

## Compute a rolling VWAP
id: vwap_window
difficulty: hard
minutes: 30
concepts: C++20, span, two pointers, integer overflow

A volume-weighted average price over the last `window` shares is a standard execution benchmark. Trades arrive in time order as `(price_ticks, qty)`. After each trade, report the VWAP of the most recent `window` shares traded so far. If the oldest contributing trade is only partly inside the window, count only that part. If fewer than `window` shares have traded, use all of them.

Return one `double` per trade, computed as `notional / shares` with the notional summed exactly as `long long`. Prices are up to 10⁷ ticks, quantities up to 10⁵, and there are up to 500 000 trades, so per-trade rescans and 32-bit arithmetic both fail.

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


def big(seed, n=500_000, window=2_000_000):
    rng = random.Random(seed)
    price, trades = 5_000_000, []
    for _ in range(n):
        price = min(10_000_000, max(1, price + rng.randrange(-500, 501)))
        trades.append([price, rng.randrange(1, 100_001)])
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
    return out + [{**big(9, 100_000, 300_000), "_name": "100k trades"}]


def build():
    return Problem(slug="vwap_window", title="Compute a rolling VWAP", difficulty="hard",
                   summary="C++20, span, two pointers, integer overflow", params=["trades", "window"],
                   reference=reference, functional_cases=cases, performance_case=big, time_limit_ms={"cpp": 40},
                   rtol=1e-9, atol=1e-9)
```
```cpp file=cpp/harness.cpp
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

# 5 · Concurrency and errors
Data races are undefined behavior. Error values beat exceptions on hot paths.

## Threads, atomics and stop tokens
id: cpp20_workers
minutes: 9
summary: Data races, atomics, mutexes, jthread cancellation and coroutines.
concepts: C++20, jthread, atomics, mutex, coroutines

Two threads accessing the same memory, at least one writing, without synchronization, is a **data race**, and a data race is undefined behavior: not "a stale value", but anything. Synchronize with one of:

- `std::mutex` with `std::scoped_lock`, for compound state. Keep the critical section short and never call unknown code while holding it.
- `std::atomic<T>` for a single value. `fetch_add` on a counter is a lock-free read-modify-write. `x = x + 1` on an atomic is two separate atomic operations and loses updates.
- A queue with a condition variable, for handing work between threads. Always wait with a predicate: `cv.wait(lock, [&] { return !q.empty() || stopping; })`, which handles spurious wakeups.

A `std::thread` that is still joinable when destroyed calls `std::terminate`. C++20's `std::jthread` requests stop and joins in its destructor. Stopping is cooperative: the worker must check its `std::stop_token`.

```cpp
std::jthread sender([&queue](std::stop_token stop) {
    while (!stop.stop_requested()) {
        if (auto msg = queue.pop_for(std::chrono::milliseconds(50))) send(*msg);   // bounded wait
    }
});
```

A worker blocked in a read with no timeout never sees the stop request. Use timeouts or `std::condition_variable_any::wait(lock, stop, pred)`, which wakes on a stop request.

A **coroutine** (`co_await`, `co_return`) suspends and resumes a function with its locals intact. It doesn't create a thread: what resumes it, and on which thread, is up to the awaitable and the library you use.

## Lost updates
id: data_race
difficulty: medium
minutes: 3
concepts: atomics, data races

```cpp
std::atomic<int> fills{0};
// 8 threads each run this 1000 times:
fills = fills + 1;
```

What can `fills` be after all threads join?

### Choices
- [ ] Always 8000, because `fills` is atomic.
- [x] Any value from 1000 to 8000, because the read and the write are separate atomic operations.
- [ ] Anything at all, because this is a data race.
- [ ] It doesn't compile.

### Explanation
Each load and each store is atomic, so there's no data race and no undefined behavior, but another thread can increment between this thread's load and store, and that increment is lost. `fills.fetch_add(1)` or `++fills` is a single atomic read-modify-write.

## Choose the facility
id: cpp20_match
difficulty: easy
minutes: 3
concepts: C++20, jthread, coroutines, concepts, span

Match each requirement to the most direct tool.

### Match
| Requirement | Facility |
|---|---|
| Ask a worker to stop and join it at scope exit | `std::jthread` |
| Suspend a handler until a packet arrives, without a thread per connection | `co_await` |
| Reject a policy type without `accept(long long) const` at the call site | Concepts |
| Pass a contiguous batch of prices with its length, without copying | `std::span` |
| Count fills from many threads without a lock | `std::atomic` |

### Explanation
Each facility solves one problem: lifetime of a thread, suspension of a computation, constraints on templates, a non-owning view of memory and indivisible updates.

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
    auto shifted = decode(true, 5).transform([](int x) { return x + 2; });
    assert(shifted && *shifted == 7);
}
```

Check before you dereference: `*bad` on an error is undefined, and `error()` on a value is undefined too. `transform` maps a success and passes an error through; `and_then` chains another step that can fail.

Exceptions or `expected`? Use exceptions for failures that unwind far (a corrupt config at startup). Use `expected` when failure is a normal outcome the immediate caller handles, such as one malformed message out of millions, where a throw per message costs microseconds.

## Keep the failure reason
id: expected_check
difficulty: easy
minutes: 2
concepts: C++23, expected, error handling

A decoder can return a temperature, report the sensor offline, or report an invalid reading. Which return type describes all three directly, given `enum class Fault { offline, invalid }`?

### Choices
- [ ] `std::optional<int>`
- [x] `std::expected<int, Fault>`
- [ ] `std::variant<int, bool>`
- [ ] `std::pair<int, bool>`

### Explanation
An optional has one empty state. `expected<int, Fault>` holds either the value or the reason. A `variant<int, bool>` could encode it, but `bool` can't name two different failures.

# 6 · C++26 by experiment
Check the feature, not the version flag.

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

## Index the parameter pack
id: pack_check
difficulty: medium
minutes: 3
concepts: C++26, pack indexing

Complete the C++26 function so it returns the third argument. Assume at least three arguments.

### Blanks
```cpp
template<class... Ts>
constexpr auto quality(Ts... xs) {
    return xs...[ [[2]] ];
}
```

### Explanation
Pack indices start at zero. `xs` is the function parameter pack; `Ts` is the type pack.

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

## Review an API boundary
id: contract_check
difficulty: medium
minutes: 3
concepts: C++26, contracts, reflection

Select every sound decision for a gateway that receives messages from other firms.

### Choices
- [x] Generate the message-to-struct decoder from the struct's members with reflection.
- [ ] Make a `pre` contract the only check that a counterparty's quantity is positive.
- [x] Validate the quantity explicitly at the boundary, then call an internal helper that states `pre (qty > 0)`.
- [ ] Increment a messages-received counter inside a contract predicate.

### Explanation
Reflection works on declarations, which is what a decoder generator needs. Contracts document guarantees between your own components; a build that ignores them must still reject bad external input, and a predicate with side effects behaves differently in every build mode.

## Date the migration
id: version_map
difficulty: medium
minutes: 4
concepts: C++14, C++17, C++20, C++23, C++26

Match each pair of features to the standard that introduced both.

### Match
| Features | First standard |
|---|---|
| Generic lambdas and `make_unique` | C++14 |
| `string_view` and `from_chars` | C++17 |
| Concepts and `jthread` | C++20 |
| `expected` and `print` | C++23 |
| Pack indexing and `inplace_vector` | C++26 |

### Explanation
A `-std=` flag selects a language mode; library features ship on their own schedule. Test the feature-test macro (`__cpp_lib_expected`, `__cpp_pack_indexing`) before removing a fallback.

# 7 · Project · A limit order book
The core of an exchange: match incoming orders against resting ones by price, then time.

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
| Cancel by id in O(1) | where an order lives | `std::unordered_map<id, {side, price, list iterator}>` |

`std::list` and `std::map` iterators stay valid when other elements are inserted or erased, which is what makes storing an iterator in the index safe. A `std::vector` per level would invalidate them on every insert or erase.

Keep a running total quantity per level so that reporting the top of book is O(1). Every fill, rest and cancel updates it.

**Trace** (asks only): resting `S1` 5 @ 101, `S2` 3 @ 101, `S3` 4 @ 102. A limit buy `B9` 10 @ 101 fills 5 from `S1` and 3 from `S2` at 101, then stops: 102 is above its limit. The remaining 2 rest as the best bid at 101.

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

Costs per operation: finding the best level is O(1) (`begin()`), creating a level O(log L) for L price levels, each fill O(1), a cancel O(1) through the index plus an O(log L) `find` on the level map. The total quantity per level makes the top of book O(1).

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
