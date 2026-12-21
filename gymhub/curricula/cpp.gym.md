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
std::vector<Order> book = {{101, 5}, {102, 3}};
Order& best = book.front();                // refers into the current buffer
book.reserve(book.capacity() + 1);         // more than the capacity: allocate, move, free the old buffer
best.qty -= 1;                             // writes into freed memory
```

Build with `-Wall -Wextra -fsanitize=address,undefined` while developing. AddressSanitizer reports this example as `heap-use-after-free` on the last line. `reserve(capacity() + 1)` always reallocates; a single `push_back` reallocates only if the vector happens to be full, and the initial capacity is up to the library. Had the vector started empty, `front()` itself would be the bug: it is undefined on an empty vector, and UBSan or a debug-mode library stops there first.

## Choose a parameter type
id: cpp_reference
difficulty: easy
minutes: 3
concepts: C++11, references, const

A caller passes a large named vector. You only need to read its elements. Which parameter avoids copying the vector and prevents the function from changing the elements through this parameter?

### Choices
- [ ] `std::vector<int> xs`
- [x] `const std::vector<int>& xs`
- [ ] `std::vector<int>& xs`

### Explanation
Passing this lvalue by value copies the vector. Both reference parameters avoid the copy, but only the const reference prevents mutation through that parameter.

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

## Build a threshold callback
id: make_alarm
difficulty: easy
minutes: 15
concepts: C++14, generic lambdas, init-capture

A latency monitor registers callbacks that run long after setup. Return a generic lambda from `make_alarm` that reports whether a reading is strictly greater than `baseline + 2`. Capture the computed threshold by value. The grader calls the returned object on integer and fractional readings after the factory has returned, so a reference capture would dangle.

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

## Which line is undefined?
id: invalidation
difficulty: medium
minutes: 3
concepts: iterator invalidation, containers

```cpp
std::vector<int> v = {1, 2, 3};
int* p = &v[0];
std::map<int, int> m = {{1, 1}};
int* q = &m[1];
v.reserve(v.capacity() + 1);         // A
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
Reserving more than the current capacity always reallocates the vector, so `p` points into freed memory. A `std::map` node never moves, so `q` stays valid after the insert.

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
id: cpp17_views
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

The result is often below 8000. Why are updates lost?

### Choices
- [ ] Atomic stores become visible to other threads only after `join`.
- [x] The load and the store are two separate atomic operations, and another thread's store can land between them and be overwritten.
- [ ] It is a data race, so the compiler may drop increments.
- [ ] The compiler merges each thread's 1000 increments into one store.

### Explanation
`fills + 1` loads, then `fills = ...` stores. Both are atomic, so there is no data race and no undefined behavior, but a thread that loaded 41 stores 42 even if three other threads stored 42, 43 and 44 in between. With adversarial scheduling the final value can be as low as 2, not 1000: a lower bound from "each thread adds 1000" doesn't hold. `fills.fetch_add(1)` or `++fills` is one atomic read-modify-write and always gives 8000.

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
#if __cpp_lib_expected >= 202211L  // transform and and_then: GCC 13+, not GCC 12
    auto shifted = decode(true, 5).transform([](int x) { return x + 2; });
    assert(shifted && *shifted == 7);
#endif
}
```

Check before you dereference: `*bad` on an error is undefined, and `error()` on a value is undefined too. `transform` maps a success and passes an error through; `and_then` chains another step that can fail. Both arrived after the first `<expected>` (library version 202211L), so GCC 12 has `expected` without them.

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
| Cancel by id without scanning | where an order lives | `std::unordered_map<id, {side, price, list iterator}>` |

`std::list` and `std::map` iterators stay valid when other elements are inserted or erased, which is what makes storing an iterator in the index safe. A `std::vector` per level would invalidate them on every insert or erase.

Keep a running total quantity per level so that reporting the top of book is O(1). Every fill, rest and cancel updates it.

**Trace** (asks only): resting `S1` 5 @ 101, `S2` 3 @ 101, `S3` 4 @ 102. A limit buy `B9` 10 @ 101 fills 5 from `S1` and 3 from `S2` at 101, then stops: 102 is above its limit. The remaining 2 rest as the best bid at 101.

## Follow the iterators through a cancel
id: cancel_trace
difficulty: medium
minutes: 3
concepts: iterator invalidation, std::list, std::vector

A price level keeps resting orders `S1, S2, S3` in arrival order. The cancel index stores an iterator to each: `it1, it2, it3`. `S2` is cancelled with `level.erase(it2)`.

If the level is a `std::vector<Resting>`, which stored iterators may the book still use?

### Choices
- [x] `it1` only
- [ ] `it1` and `it3`
- [ ] all three
- [ ] none

### Explanation
`vector::erase` shifts `S3` down into `S2`'s slot and invalidates every iterator at or after the erased position. `it3` now points one past the last element, and a later cancel of `S3` through it is undefined behavior. With `std::list`, erasing `S2` invalidates only `it2`: `it1` and `it3` stay valid, which is why the order book uses a list per level.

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
