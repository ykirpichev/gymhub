---
id: cpp
title: Modern C++
publish: upload
langs: cpp
gpu: false
order: 2.4
---

Learn modern C++ by upgrading a sensor monitor one standard at a time. Start with C++11, explore the changes in C++14, C++17, C++20, C++23 and C++26, then build a fixed-capacity event log.

- [C++ language and library support by version](https://en.cppreference.com/cpp/compiler_support): Look up when a feature arrived and which toolchains implement it.
- [GCC language support](https://gcc.gnu.org/projects/cxx-status.html): Check compiler flags and implementation notes.
- [C++ feature-test macros](https://en.cppreference.com/cpp/feature_test): Check individual language and library features.
- [Pack indexing](https://en.cppreference.com/cpp/language/pack_indexing): Compare type and expression indexing.
- [The reflection operator](https://en.cppreference.com/cpp/language/operator_reflection): Explore compile-time metadata.
- [Contract evaluation](https://eel.is/c++draft/basic.contract.eval): Compare ignoring, observing and enforcing an assertion.

# 1 · Your C++11 starting point
Read a function signature and decide when a vector should be copied or borrowed.

## Trace a C++ function
id: cpp_baseline
minutes: 7
summary: Understand a range loop, a const reference and a vector before upgrading the code.
concepts: C++11, references, vectors, loops

A freezer sends a batch of signed temperatures every minute. Count how many readings are at or below freezing, including zero. If you know loops and functions, you can start here. If you already write C++11, jump to chapter 2 for the first upgrades.

The board supplies the entry point and compiles in C++20 mode. The C++14 and C++17 solutions use only features available in those standards. Later chapters include local experiments for newer compilers.

```cpp
#include <cstddef>
#include <vector>

std::size_t freezing(const std::vector<int>& xs) {
    std::size_t count = 0;
    for (int x : xs) {
        if (x <= 0) ++count;
    }
    return count;
}
```

C++ puts the result type first. `std::vector<int>` owns a growable array. The `&` in the parameter lets the function use the caller’s vector directly. `const` blocks modification through this reference. The loop copies one integer at a time.

**Trace it** · What does the function return for `[3, -2, 0, 7]` and for an empty batch?

<details><summary>Show the reasoning</summary>

The counter goes 0 → 0 → 1 → 2 → 2. An empty batch skips the loop, so the initialized value 0 is returned.

</details>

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

# 2 · C++14 and resource ownership
Start with the C++11 ownership model and use C++14 to build a configurable filter.

## Transfer a resource to a callback
id: cpp14_ownership
minutes: 8
summary: Trace RAII, move semantics, make_unique and lambda init-capture.
concepts: C++14, RAII, moves, lambdas

C++ ties resource release to object lifetime through RAII. A vector destroys its elements and releases its storage when the vector dies. A C++11 `std::unique_ptr<T>` similarly manages a single object. Copying this pointer is disabled. Moving it transfers ownership.

C++14 added `std::make_unique` to construct an owned object and **init-capture** to initialize a new variable inside a lambda. Together they let a deferred check own its configuration.

```cpp
#include <memory>
#include <utility>

auto make_alarm(int limit) {
    auto p = std::make_unique<int>(limit);
    return [cut = std::move(p)](int x) { return x > *cut; };
}
```

`std::move` makes the source eligible for a move. The construction of `cut` actually transfers ownership. Here `p` becomes empty and the returned closure owns the integer. The function’s deduced `auto` return type is also a C++14 feature. For a single integer in real code, capturing `[limit]` by value is simpler. The same ownership pattern scales to a noncopyable device handle.

**Predict** · Can you inspect the moved-from name?

<details><summary>Show the reasoning</summary>

In C++ you can test this moved-from `unique_ptr` for null. Many other moved-from standard objects are valid with unspecified values.

</details>

## Find the dangling capture
id: capture_check
difficulty: medium
minutes: 3
concepts: C++14, lifetimes

A function takes `int limit` by value and returns a callback to run tomorrow. Which callback would access a dead local when called?

### Choices
- [ ] `[limit](int x) { return x > limit; }`
- [x] `[&limit](int x) { return x > limit; }`
- [ ] `[cut = limit](int x) { return x > cut; }`

### Explanation
The parameter dies when the function returns. Capturing by reference leaves a dangling reference. The two value captures keep independent integers.

## One filter for several types
id: cpp14_generic
minutes: 6
summary: Use a generic lambda with an algorithm and run a loop at compile time.
concepts: C++14, constexpr, generic lambdas

C++11 lambdas needed named parameter types. C++14 lets `auto` stand for a deduced type. Think of the lambda as an object with a templated call operator.

```cpp
auto warm = [limit = 4](auto x) { return x > limit; };
auto n = std::count_if(xs.begin(), xs.end(), warm);
```

`std::count_if` from `<algorithm>` tests each element in the half-open iterator range. The same `warm` works on `int` and `double` readings. Capture the limit once. The comparison type is deduced at each instantiation.

C++14 also relaxed `constexpr` functions to allow local variables and loops. A constant-expression context such as `static_assert` requires compile-time evaluation.

```cpp
constexpr int capacity(int groups) {
    int slots = 0;
    for (int i = 0; i < groups; ++i) slots += 4;
    return slots;
}
static_assert(capacity(3) == 12, "slot count");
```

**Predict** · Must `capacity(n)` run at compile time if `n` came from a file?

<details><summary>Show the reasoning</summary>

No. `constexpr` permits constant evaluation for suitable arguments. The runtime call is valid too. C++20’s `consteval` is the choice when an immediate invocation must be a constant expression.

</details>

## Build a reusable C++14 alarm
id: make_alarm
difficulty: easy
minutes: 15
concepts: C++14, generic lambdas, init-capture

Return a generic lambda from `make_alarm`. It should report whether a reading is strictly greater than `baseline + 2`. Capture the computed threshold by value. The grader calls the returned object on both integer and fractional readings after the factory returns.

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
    return Problem(slug="make_alarm", title="Build a reusable C++14 alarm", difficulty="easy",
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

# 3 · C++17 and missing data
Use structured bindings and vocabulary types to describe a packet’s possible states.

## Replace the sentinel
id: cpp17_optional
minutes: 8
summary: Combine optional, structured bindings and an if initializer.
concepts: C++17, optional, structured bindings

Suppose `-1` used to mean “offline”. The first time the freezer reports −1 °C, the interface loses a real sample. C++17 introduced `std::optional<T>` in `<optional>`. Its engagement flag is independent of the contained value.

```cpp
#include <optional>
#include <utility>

std::optional<int> read(std::pair<bool, int> packet) {
    auto [online, value] = packet;
    if (!online) return std::nullopt;
    return value;
}
```

The structured binding names each part of the pair. `auto [a, b] = packet` makes a copy of the pair. `const auto& [a, b] = packet` binds to the existing object without copying. C++17 also permits an initializer inside `if`.

```cpp
if (auto x = read({true, 0}); x) {
    log_reading(*x);
} else {
    log_offline();
}
```

Only dereference after establishing that the optional has a value. The variable `x` is in scope through the `else` branch.

**Predict** · What happens for a present zero?

<details><summary>Show the reasoning</summary>

The optional contains an integer, so the condition succeeds and the logger receives 0. Testing `*x` instead would confuse the value with its presence and would be unsafe for an empty optional.

</details>

## Decode a packet without copying its name
id: cpp17_views
minutes: 8
summary: Separate a borrowed string_view from an owning string and visit alternatives.
concepts: C++17, string_view, variant, if constexpr

`std::string_view` from `<string_view>` holds a pointer and a length. It can inspect a substring without allocating. A view can end before the underlying string’s terminator. Pass the length when forwarding its data.

```cpp
std::string_view key(std::string_view line) {
    return line.substr(0, line.find('='));
}
```

The caller must keep the characters alive and stable while using the result.

When a packet carries either a numeric sample or an error message, C++17’s `std::variant` represents alternatives. `std::visit` calls a visitor on the active value. `if constexpr` discards the unused branch for each instantiation in this template.

```cpp
#include <string>
#include <type_traits>
#include <variant>

using Packet = std::variant<int, std::string>;
std::string describe(const Packet& p) {
    return std::visit([](const auto& x) {
        if constexpr (std::is_integral_v<std::decay_t<decltype(x)>>)
            return std::to_string(x);
        else
            return x;
    }, p);
}
```

**Predict** · Why can’t an ordinary `if` replace `if constexpr` here?

<details><summary>Show the reasoning</summary>

Both branches of an ordinary `if` must compile for each instantiated type. `std::to_string` has no overload taking a `std::string`.

</details>

## Spot the expired view
id: view_lifetime
difficulty: medium
minutes: 3
concepts: C++17, lifetimes

Assume `key` returns a view into its argument. Which initialization leaves `k` dangling before the next statement?

### Choices
- [ ] `auto k = key("room=2");`
- [x] `auto k = key(std::string("room=2"));`
- [ ] `std::string line = "room=2"; auto k = key(line);` with `line` still alive and unchanged

### Explanation
A temporary string is destroyed at the end of the full expression. The literal has static storage duration. The named string remains alive in the stated scope.

## Return the first online reading
id: first_online
difficulty: easy
minutes: 12
concepts: C++17, optional, structured bindings

Each pair holds a status (1 for online, 0 for offline) followed by a signed temperature. Return the first online temperature or `std::nullopt` if none exists. Practice a structured binding by const reference.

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

# 4 · C++20 and generic pipelines
Constrain an interface, borrow a span and evaluate lazy range adapters.

## Require what you use
id: cpp20_concepts
minutes: 7
summary: Use concepts and requires expressions to constrain a template.
concepts: C++20, concepts, requires, span

A template that calls `alarm.fires(x)` used to reveal an unsuitable argument deep inside its implementation. A C++20 concept lets you describe that requirement at the boundary.

```cpp
#include <concepts>
#include <span>

template<class T>
concept Alarm = requires(const T& a, int x) {
    { a.fires(x) } -> std::same_as<bool>;
};

int count(std::span<const int> xs, const Alarm auto& alarm) {
    int n = 0;
    for (int x : xs) n += alarm.fires(x);
    return n;
}
```

The expression must work on a const object and return exactly `bool`. A C++ type satisfies this concept through its interface. The concept cannot prove that the alarm checks the right threshold.

`std::span<const int>` is a non-owning view over contiguous integers. A vector, a built-in array or a subrange can supply the data. It includes the length. The C++ caller has to track invalidation.

**Predict** · What happens to a span when its source vector reallocates?

<details><summary>Show the reasoning</summary>

The span still points into the old storage. Retire it before modifying the vector and obtain a fresh span afterwards.

</details>

## Will the concept accept it?
id: concept_check
difficulty: medium
minutes: 3
concepts: C++20, concepts

The concept above requires `{ a.fires(x) } -> std::same_as<bool>` for `const T& a` and `int x`. Which public declaration works?

### Choices
- [ ] `int fires(int) const;`
- [ ] `bool fires(int);`
- [x] `bool fires(int) const;`

### Explanation
A convertible integer fails the exact type requirement. A non-const member cannot be called on this const object.

## Delay the work until iteration
id: cpp20_ranges
minutes: 7
summary: Trace filter, transform and take in a lazy view.
concepts: C++20, ranges, views, iterators

With C++20 ranges you can describe the computation in data-flow order. Each pipe passes the previous range to an adapter from `<ranges>`.

```cpp
auto display = xs
    | std::views::filter([](int x) { return x >= 0; })
    | std::views::transform([](int x) { return x * 2; })
    | std::views::take(2);
for (int x : display) show(x);
```

For `[-5, 3, -1, 2, 8]` the first two survivors are 3 and 2. The display receives 6 and 4. Creating this view does not build an output vector. The loop pulls values through the adapters. Keep the input and anything captured by reference alive throughout iteration. Use pure predicates because iterator operations may perform more checks than there are output values.

A view over this vector can be traversed again. To save its values for later, copy them into an owning container.

**Predict** · Move `take(2)` to the front. Which values are displayed?

<details><summary>Show the reasoning</summary>

Only 6. The initial two inputs are −5 and 3. Filtering those leaves one value.

</details>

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

## What happens when the worker stops?
id: cpp20_workers
minutes: 7
summary: Distinguish jthread cancellation, coroutine suspension and module boundaries.
concepts: C++20, jthread, coroutines, modules

Imagine a background worker draining the alert queue. Destroying a joinable C++11 `std::thread` terminates the program. C++20’s `std::jthread` requests stop and joins on destruction when joinable. A stop request is cooperative. The worker needs a way to notice it.

```cpp
#include <thread>

void drain() {
    std::jthread worker([](std::stop_token stop) {
        while (!stop.stop_requested()) {
            // Process one bounded chunk of work.
        }
    });
    // Do other work until this scope ends.
}
```

Keep borrowed state alive until the worker joins. In a single block, declare the state before the worker so reverse destruction order joins the worker first.

Two other C++20 changes solve different problems in the same monitor.

- A **coroutine** can suspend at `co_await` and later resume with its local state intact. The awaitable and surrounding runtime determine how resumption happens. Suspension does not inherently start a thread.
- A **module** can expose the decoder’s public declarations with `export`. Clients use `import sensor;`. The build must arrange for the module interface to be available before compiling importers.

**Predict** · A worker blocks forever in an ordinary read. Does destroying the `jthread` guarantee prompt exit?

<details><summary>Show the reasoning</summary>

No. A stop request cannot force the read to return. Use cancellation-aware I/O or bound the time spent waiting so the worker can check the request.

</details>

## Choose a C++20 facility
id: cpp20_match
difficulty: easy
minutes: 3
concepts: C++20, coroutines, modules, jthread

Choose the most direct tool for each requirement.

### Match
| Requirement | Facility |
|---|---|
| Request stop and join at scope exit | `std::jthread` |
| Suspend while waiting for a packet | `co_await` |
| Export a decoder interface to importers | Modules |
| Check that a type supports an operation | Concepts |
| Borrow a contiguous interval with a size | `std::span` |

### Explanation
Separate the lifetime of a worker from the point where a computation can suspend. Modules control interface visibility, concepts constrain templates and spans describe memory.

# 5 · C++23 as a bridge to C++26
Carry a reason for failure and check the capabilities of a specific toolchain.

## Return typed errors with C++23
id: cpp23_expected
minutes: 7
summary: Use expected when the caller needs to distinguish offline from malformed input.
concepts: C++23, expected, error handling

C++17’s `optional<int>` can tell a caller that a reading is absent. For recovery, the caller must know whether to reconnect or reject the data. C++23’s `std::expected<T, E>` carries either a value or an error of type `E`.

**Local experiment** · Save this complete file as `decode.cpp` and run `c++ -std=c++23 decode.cpp -o decode && ./decode` with a supporting library. The assertions are silent on success.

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
}
```

Check engagement before using `*good`, and check for failure before calling `error()`. Use `good.transform([](int x) { return x + 2; })` to adjust a successful reading while preserving any failure.

Two more C++23 additions simplify the previous chapter’s display loop. `std::ranges::to<std::vector>()` materializes a range as a vector and `std::print` writes formatted output. A compiler may support the language mode while its library is still missing one of these facilities.

**Try it** · Add an assertion for `decode(false, 101)`. Which error wins?

<details><summary>Show the reasoning</summary>

The first guard returns `Fault::offline`. Check `auto x = decode(false, 101); assert(!x && x.error() == Fault::offline);` inside `main`.

</details>

## Keep the failure reason
id: expected_check
difficulty: easy
minutes: 2
concepts: C++23, expected, error handling

A caller needs a successful temperature, a disconnected sensor or an invalid value. Which type can describe all three outcomes directly, using a two-case `Fault` enum?

### Choices
- [ ] `std::optional<int>`
- [x] `std::expected<int, Fault>`
- [ ] `std::span<const int>`

### Explanation
An optional has one empty state. An expected value can carry a typed reason for a failure, leaving every integer available for data.

# 6 · C++26 by experiment
Index a parameter pack, inspect metadata, distinguish contracts from input checks and choose a bounded container.

## Select a field at compile time
id: cpp26_pack
minutes: 9
summary: Run a C++26 pack indexing example with a C++20 fallback.
concepts: C++26, pack indexing, feature detection

Suppose a device sends a channel ID, temperature and quality flag as separate parameters. A parameter pack represents a sequence of arguments with possibly different types. C++26 adds direct indexing of a pack with a compile-time index. `xs...[1]` selects the second parameter and `Ts...[1]` denotes its type in a type context.

**Local experiment** · Save as `field.cpp`. Compile with `c++ -std=c++20 field.cpp -o field && ./field`, then change the flag to `-std=c++26`. Some compilers spell the newer mode `-std=c++2c`. The output says which path ran. The board’s C++20 mode can only take the tuple path.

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

This example deliberately takes and returns small values by copy. `std::tie` builds a tuple of references to the local parameters. The deduced `auto` result copies the selected value before the function returns. The preprocessor checks both the language mode and the feature macro. Some compilers advertise pack indexing as an extension even in C++20 mode, where strict builds can reject it.

**Try it** · Replace `field<1>` with `field<3>` in the assertion. Where does compilation fail?

<details><summary>Show the reasoning</summary>

The constraint checks `3 < 3`, which is false. Neither body runs. Restore the original index and try selecting the boolean at index 2.

</details>

## Index the parameter pack
id: pack_check
difficulty: medium
minutes: 3
concepts: C++26, pack indexing

Complete the C++26 function body with the index that selects the third argument by value. Assume at least three arguments. Use the numeric index without spaces.

### Blanks
```cpp
template<class... Ts>
constexpr auto quality(Ts... xs) {
    return xs...[ [[2]] ];
}
```

### Explanation
Pack indices start at zero. The expression names the parameter pack `xs`, while `Ts` is the type pack.

## Reflect on a type and state a contract
id: cpp26_contracts
minutes: 8
summary: Distinguish compile-time reflection from runtime preconditions.
concepts: C++26, reflection, contracts

A device schema changes and the serializer silently omits a field. C++26 static reflection gives a program compile-time information about its own declarations. The reflection operator `^^` can produce a `std::meta::info` describing an entity. A splice such as `[:info:]` can use reflected information back in code. That enables tools such as serializers that enumerate members at compile time.

**Read these C++26 snippets** · Reflection and contracts need separate compiler support. These sketches are for discussion on the board.

```cpp
#include <meta>
struct Reading { int channel; int value; };
constexpr auto info = ^^Reading;
using SameReading = [:info:];
```

The reflection describes the type. It cannot tell us whether this packet’s denominator is zero. A contract can state a condition the caller must satisfy.

```cpp
double mean(double sum, int count)
    pre (count > 0)
{
    return sum / count;
}
```

A precondition describes valid calls. A postcondition can describe a result and `contract_assert` can state an internal invariant. A build may **ignore** assertions, **observe** a violation and potentially continue, or use a terminating checking mode such as **enforce** or **quick-enforce**. Keep essential work and side effects out of predicates.

**Review** · The network sends an empty batch. Should the decoder depend on the precondition to reject it?

<details><summary>Show the reasoning</summary>

No. Check the count at the input boundary and return a typed error for an empty batch. Once the caller has established a positive count, the contract documents that guarantee for the internal helper.

</details>

## Review an API boundary
id: contract_check
difficulty: medium
minutes: 3
concepts: C++26, contracts, reflection

Select every sound design decision for packets arriving from an external device.

### Choices
- [x] Inspect the declared fields of a packet type at compile time with reflection.
- [ ] Put the only check for malformed network input inside a precondition.
- [x] Reject invalid counts explicitly before invoking a helper that requires a positive count.
- [ ] Increment a required packet counter in a contract predicate.

### Explanation
Metadata describes declarations. External values require explicit handling, and an ignored assertion may never evaluate its predicate.

## Fit a log into four slots
id: cpp26_buffer
minutes: 7
summary: Compare the size and capacity of array, vector and inplace_vector.
concepts: C++26, inplace_vector, capacity

The monitor has room for four alerts. When a fifth arrives, it must report a drop without overwriting history. Compare the containers before choosing a policy.

| Container | Initial size | What limits growth? |
|---|---|---|
| `std::array<int, 4> a{}` | 4 | Fixed size. Track occupied slots separately. |
| `std::vector<int> v; v.reserve(4);` | 0 | Can allocate more when necessary. |
| C++26 `std::inplace_vector<int, 4> v;` | 0 | Fixed capacity with element storage inside the object. |

Check library support with `<version>` before including the new header. An ordinary `push_back` on a full `inplace_vector` throws `std::bad_alloc`. Use `try_push_back` to branch on available space.

```cpp
#include <version>
#if defined(__cpp_lib_inplace_vector) && __cpp_lib_inplace_vector >= 202406L
#include <inplace_vector>
std::inplace_vector<int, 4> log_entries;
bool record(int value) {
    return static_cast<bool>(log_entries.try_push_back(value));
}
#endif
```

The returned handle tests false when full. A fixed-capacity container stores its elements in the object, wherever that object lives. Elements like strings may still manage their own allocations.

**Predict** · If you reserve four slots in a std::vector and push five integers, how many are retained if allocation succeeds?

<details><summary>Show the reasoning</summary>

All five. Enforce a logical limit with a separate length check or a fixed array plus a used count.

</details>

## Date the migration
id: version_map
difficulty: medium
minutes: 4
concepts: C++14, C++17, C++20, C++23, C++26

Match each feature pair to the standard that first introduced both.

### Match
| Features | First standard |
|---|---|
| Generic lambdas and `make_unique` | C++14 |
| Structured bindings and `optional` | C++17 |
| Concepts and ranges | C++20 |
| `expected` and `print` | C++23 |
| Pack indexing and `inplace_vector` | C++26 |

### Explanation
Language and library features have separate implementation schedules. A version flag selects a mode. Verify the specific feature and its header before removing a fallback.

# 7 · Project — a bounded alarm log
Detect transitions, preserve their order and account for every dropped event across the batch.

## Write the state machine first
id: log_design
minutes: 6
summary: Trace a burst of high readings and define exactly when an event occurs.
concepts: state machines, invariants, testing

An alarm fires when a temperature first rises **above 4**. It stays active until the next reading at or below 4. Each batch starts inactive. Logging every high reading would fill the buffer during one long incident. Record just the first index of each incident.

| Index | Reading | Was active? | Action |
|---|---|---|---|
| 0 | 7 | No | Emit 0 |
| 1 | 8 | Yes | Stay active |
| 2 | 4 | Yes | Reset |
| 3 | 5 | No | Emit 3 |
| 4 | 2 | Yes | Reset |

Before processing an element, `active` describes the previous reading or starts false. First decide whether a transition occurred. Then set `active` to the current reading’s status. Keep event detection separate from what happens when storage fills.

**Design check** · If the log is full and a new incident lasts ten readings, how many drops should the monitor report?

<details><summary>Show the reasoning</summary>

One. Continue updating the state even after an insertion fails. Otherwise each high reading can look like a fresh transition.

</details>

## Find every incident start
id: transitions
difficulty: medium
minutes: 15
concepts: C++20, state machines

Return all zero-based positions where a reading above 4 begins a new incident. The first reading can start one. A value at or below 4 resets the alarm. There are at most 10,000 readings.

`[7, 8, 4, 5, 2]` gives `[0, 3]`. Save this detector for the bounded version.

### Hints
- Track a boolean for the previous reading.
- Use an integer counter to track the current index in a range loop.

### Starter

```cpp
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    return {};
}
```

### Solution

```cpp
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::vector<int> events;
    bool active = false;
    int i = 0;
    for (int x : xs) {
        if (x > 4 && !active) events.push_back(i);
        active = x > 4;
        ++i;
    }
    return events;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    events = [i for i, x in enumerate(xs) if x > 4 and (i == 0 or xs[i - 1] <= 4)]
    return events

def cases():
    return [{"xs": xs} for xs in [
        [], [4, 4, -1], [7, 8, 4, 5, 2], [5], [8, 8, 8], [0, 5, 4, 9],
        [5, 4] * 4, [5, 4] * 5 + [7, 8, 9], [9, 0] * 100, [4] * 500 + [5],
    ]]

def build():
    return Problem(slug="transitions", title="Find every incident start", difficulty="medium",
                   summary="C++20, state machines", params=["xs"], reference=reference, functional_cases=cases)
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
Use the old state to decide whether to append. Updating the state first would suppress every event. Time is linear with constant space beyond the output.

```cpp
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::vector<int> events;
    bool active = false;
    int i = 0;
    for (int x : xs) {
        if (x > 4 && !active) events.push_back(i);
        active = x > 4;
        ++i;
    }
    return events;
}
```

## Keep four events and count the drops
id: bounded_log
difficulty: hard
minutes: 25
concepts: C++20, C++26, capacity

Process at most 10,000 readings in one pass. Start inactive, record an index on entry into the region above 4, and reset on any reading at or below 4. Keep the first four incident indices. Count each subsequent incident once as a drop.

Return `[drops, ...kept_indices]`. Empty input gives `[0]`. For `[5, 4, 6, 0, 7, 0, 8, 0, 9, 9]` the answer is `[1, 0, 2, 4, 6]`. Use fixed storage while processing, then create the result vector. The grader checks behavior. Review your space usage separately.

**Port it** · Start with a C++20 array. On a supporting C++26 library, replace the array and used count with `std::inplace_vector<int, 4>`. Increment the drop count when `try_push_back` fails.

### Hints
- Write down the invariant `kept + drops = incident starts seen`.
- Never return early just because four positions were saved.
- Copy only the used prefix of the array to the result.

### Starter

```cpp
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    return {};
}
```

### Solution

```cpp
#include <array>
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::array<int, 4> slots{};
    std::size_t used = 0;
    int drops = 0, i = 0;
    bool active = false;
    for (int x : xs) {
        if (x > 4 && !active) {
            if (used < slots.size()) slots[used++] = i;
            else ++drops;
        }
        active = x > 4;
        ++i;
    }
    std::vector<int> out{drops};
    out.insert(out.end(), slots.begin(), slots.begin() + used);
    return out;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(xs):
    events = [i for i, x in enumerate(xs) if x > 4 and (i == 0 or xs[i - 1] <= 4)]
    return [max(0, len(events) - 4), *events[:4]]

def cases():
    return [{"xs": xs} for xs in [
        [], [4, 4, -1], [7, 8, 4, 5, 2], [5], [8, 8, 8], [0, 5, 4, 9],
        [5, 4] * 4, [5, 4] * 5 + [7, 8, 9], [9, 0] * 100, [4] * 500 + [5],
        [5, 4, 6, 0, 7, 0, 8, 0, 9, 9], [5, 4] * 5000,
    ]]

def build():
    return Problem(slug="bounded_log", title="Keep four events and count the drops", difficulty="hard",
                   summary="C++20, C++26, capacity", params=["xs"], reference=reference, functional_cases=cases)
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
The fifth incident changes only the drop counter and alarm state. A continuing incident changes neither count. The detector scans once and stores four indices plus a constant amount of state. A split stream would need to carry the active flag and global offset across batches.

```cpp
#include <array>
#include <span>
#include <vector>

std::vector<int> solve(std::span<const int> xs) {
    std::array<int, 4> slots{};
    std::size_t used = 0;
    int drops = 0, i = 0;
    bool active = false;
    for (int x : xs) {
        if (x > 4 && !active) {
            if (used < slots.size()) slots[used++] = i;
            else ++drops;
        }
        active = x > 4;
        ++i;
    }
    std::vector<int> out{drops};
    out.insert(out.end(), slots.begin(), slots.begin() + used);
    return out;
}
```
