---
id: cpp
title: Modern C++
publish: upload
langs: cpp
gpu: false
order: 2.4
---

Learn modern C++ by writing it: the core language, the standard containers and algorithms, ownership and move semantics, `string_view` and `optional`, templates and ranges, threads and typed errors. Each chapter has one short lesson, one combined check and several coding labs. The last chapter is a project: a limit order book.

The board compiles labs as C++20 with g++. Lessons on C++23 and C++26 include local experiments for newer toolchains.

- [cppreference compiler support](https://en.cppreference.com/w/cpp/compiler_support): When each feature arrived and which compilers implement it.
- [C++ Core Guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines): Resource management (R), functions (F), concurrency (CP).
- [Feature-test macros](https://en.cppreference.com/w/cpp/feature_test): Detect a feature instead of a version number.
- [FIX Trading Community standards](https://www.fixtrading.org/standards/): The message format behind the parsing lab.

# 1 · Types, strings and functions
Values, references, `std::string` and functions: enough to write and test small programs.

## Types, references and functions
id: cpp_basics
minutes: 11
summary: Fundamental types, auto, const, references, passing arguments, std::string and stream I/O.
concepts: types, auto, const, references, std::string, iostream

```cpp
#include <cstdint>
#include <iostream>
#include <string>

int count = 7;                 // at least 32 bits in practice; overflow of signed ints is undefined
long long total = 1LL << 40;   // use 64 bits for sizes, money in cents, timestamps
std::int32_t exact = 5;        // fixed width from <cstdint>
double ratio = 7 / 2;          // 3.0: integer division happens first
auto n = 3u;                   // auto deduces unsigned int
const std::string name = "db";

std::string label(const std::string& host, int port = 5432) {   // read-only, no copy
    return host + ":" + std::to_string(port);
}

void bump(int& x) { ++x; }     // a reference parameter modifies the caller's variable

int main() {
    std::string s = label(name);          // "db:5432"
    s += "/primary";
    if (s.find("primary") != std::string::npos) std::cout << s.substr(0, 2) << '\n';
    for (char c : s) { /* bytes, not Unicode characters */ }
}
```

How to pass arguments:

| You need | Parameter |
|---|---|
| a cheap value (`int`, `double`, a small struct) | `T` |
| to read something large | `const T&` |
| to modify the caller's object | `T&` |
| to keep your own copy | `T` and `std::move` it into place |

Unsigned arithmetic wraps: `s.size() - 1` is huge when `s` is empty. Compile with `-Wall -Wextra -fsanitize=address,undefined` while learning; the sanitizers turn silent undefined behavior into a report at the faulty line.

## Check: types and functions
id: basics_check
difficulty: easy
minutes: 4
concepts: integer division, references, strings, unsigned

Fill in what each line prints.

### Blanks
```cpp
std::cout << 7 / 2 << ' ' << 7 % 3 << ' ' << 7.0 / 2;       // [[3 1 3.5]]
int a = 1; int& r = a; r = 5; std::cout << a;                // [[5]]
std::string s = "api-v2"; std::cout << s.substr(4) << s.find('-');   // [[v23]]
std::string e; std::cout << (e.size() - 1 > 1000);          // [[1]]
std::cout << std::to_string(3) + "x" + std::to_string(4);    // [[3x4]]
```

### Explanation
Integer division truncates. A reference is another name for `a`. `substr(4)` takes the rest of the string and `find` returns the index 3. `e.size() - 1` wraps around to the largest `size_t`, which is why loops written `i <= s.size() - 1` break on empty strings.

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

# 2 · Standard containers
`vector` by default; hash maps, sets, heaps and lists when the access pattern asks for them.

## Choosing a container
id: cpp_containers
minutes: 10
summary: The standard containers, their costs, structured bindings and the operator[] trap.
concepts: vector, unordered_map, map, set, deque, list, priority_queue

```cpp
std::vector<int> v{3, 1, 2};
v.push_back(4); v.reserve(1000);          // reserve avoids repeated reallocation
std::array<int, 3> fixed{};               // size known at compile time, no heap

std::unordered_map<std::string, int> hits;
++hits["/api"];                           // operator[] inserts 0 first if the key is missing
if (auto it = hits.find("/x"); it != hits.end()) { /* found, nothing inserted */ }
for (const auto& [path, n] : hits) { }    // structured bindings; order is unspecified

std::map<long long, int> by_time;         // sorted by key; lower_bound for ranges
std::set<int> ids{5, 1, 5};               // {1, 5}
std::deque<int> q; q.push_front(1); q.push_back(2);
std::priority_queue<int> top;             // max-heap; std::greater<int> for a min-heap
```

| Container | Lookup | Insert / erase | Notes |
|---|---|---|---|
| `vector` | index O(1) | back O(1) amortized, middle O(n) | contiguous, the default choice |
| `deque` | index O(1) | both ends O(1) | references stay valid on push at the ends |
| `list` | none | O(1) anywhere with an iterator | iterators never invalidated by other edits |
| `map` / `set` | O(log n) | O(log n) | ordered, nodes never move |
| `unordered_map` / `set` | O(1) average | O(1) average | rehash invalidates iterators |
| `priority_queue` | top O(1) | O(log n) | heap on a vector |

Start with `vector`; switch when an operation you repeat is slow on it. Use `find` or `contains` (C++20) to test for a key: `operator[]` on a `const` map doesn't compile, and on a non-const map it inserts.

## Check: containers
id: containers_check
difficulty: easy
minutes: 4
concepts: operator[], set, map ordering, priority_queue

Fill in the results.

### Blanks
```cpp
std::unordered_map<std::string, int> m; if (m["a"] == 0) {} std::cout << m.size();   // [[1]]
std::set<int> s{4, 1, 4, 2}; std::cout << s.size() << *s.begin();                  // [[31]]
std::map<int, char> t{{3, 'c'}, {1, 'a'}}; std::cout << t.begin()->second;         // [[a]]
std::priority_queue<int> pq; for (int x : {2, 9, 4}) pq.push(x); std::cout << pq.top();   // [[9]]
std::vector<int> v(3); v.push_back(1); std::cout << v.size();                       // [[4]]
```

### Explanation
`operator[]` inserted `"a"` while reading it. A set keeps one copy of each value, in order. A map iterates by key. `priority_queue` is a max-heap. `vector<int> v(3)` already has three zeros.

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

# 3 · Algorithms, iterators and lambdas
Prefer a named algorithm to a raw loop, and know what it costs.

## Algorithms and lambdas
id: cpp_algorithms
minutes: 11
summary: Iterator ranges, sort with comparators, erase-remove, binary search, accumulate, nth_element and lambda captures.
concepts: algorithm, numeric, iterators, lambdas, comparators

Algorithms take a half-open range `[first, last)` of iterators.

```cpp
#include <algorithm>
#include <numeric>

std::sort(v.begin(), v.end());                                   // O(n log n), not stable
std::sort(v.begin(), v.end(), [](const Row& a, const Row& b) {   // "a goes before b"
    return a.score > b.score;
});
std::stable_sort(rows.begin(), rows.end(), by_score);            // keeps ties in input order

auto it = std::lower_bound(v.begin(), v.end(), 42);              // first element >= 42 (v sorted)
long long sum = std::accumulate(v.begin(), v.end(), 0LL);       // 0LL: accumulate in long long
v.erase(std::remove_if(v.begin(), v.end(), [](int x) { return x < 0; }), v.end());
std::nth_element(v.begin(), v.begin() + k, v.end());             // k-th smallest in O(n) average
auto [lo, hi] = std::minmax_element(v.begin(), v.end());
```

A comparator must be a strict weak ordering: `comp(a, a)` is `false`. Using `<=` breaks `std::sort` and can crash it.

Lambdas capture by value `[x]`, by reference `[&x]`, or with an initializer `[limit = base + 2]`. A lambda that runs later (a callback, a thread) must not capture locals by reference: they will be gone.

`std::accumulate(v.begin(), v.end(), 0)` sums in `int` because the initial value is `int`, and overflows on large inputs. `std::remove_if` alone doesn't shrink the vector; it returns the new logical end.

## Check: algorithms
id: algorithms_check
difficulty: medium
minutes: 4
concepts: remove_if, lower_bound, accumulate, captures

Fill in the results.

### Blanks
```cpp
std::vector<int> v{1, 5, 2, 5};
auto end = std::remove(v.begin(), v.end(), 5); std::cout << v.size();      // [[4]]
std::vector<int> w{10, 20, 20, 30};
std::cout << std::lower_bound(w.begin(), w.end(), 20) - w.begin();        // [[1]]
std::cout << std::upper_bound(w.begin(), w.end(), 20) - w.begin();        // [[3]]
std::vector<int> big(3, 1'000'000'000);
std::cout << (std::accumulate(big.begin(), big.end(), 0LL) > 0);          // [[1]]
int base = 1; auto f = [base] { return base * 10; }; base = 5; std::cout << f();   // [[10]]
```

### Explanation
`remove` only moves the kept elements forward, so the size is unchanged until `erase`. `lower_bound` finds the first 20, `upper_bound` the position after the last. With `0LL` the sum is done in `long long`; with `0` it would overflow `int`. A by-value capture copies `base` when the lambda is created.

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

def big(seed=0):
    rng = random.Random(seed)
    return {"sessions": [[i, rng.randrange(1000)] for i in range(1_000_000)], "now": 500}


def extra():
    return [{**big(7), "_name": "1M sessions, half expired"}]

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

def big(seed=0):
    rng = random.Random(seed)
    w = []
    for _ in range(500_000):
        s = rng.randrange(10**9)
        w.append([s, s + rng.randrange(1, 3000)])
    return {"windows": w}


def extra():
    return [{**big(7), "_name": "500k windows"}]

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

# 4 · Lifetimes, RAII and move semantics
Who owns each object, when it dies, and what a move leaves behind.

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

## Manage resource lifetimes with RAII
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

## Check: lifetimes and moves
id: ownership_check
difficulty: medium
minutes: 4
concepts: dangling references, iterator invalidation, noexcept, moves

Match each snippet to what happens.

### Match
| Snippet | Outcome |
|---|---|
| `auto cb = [&limit](int x) { return x > limit; };` returned from the function that owns `limit` | Dangling reference when called |
| `int* p = &v[0]; v.reserve(v.capacity() + 1); *p = 1;` | Write through an invalidated pointer |
| `std::string_view sym = make_symbol();` then `sym.size()` | View of a destroyed temporary |
| `int* q = &m[1]; m[2] = 2; *q = 3;` with `std::map<int, int> m` | Safe: map nodes never move |
| A `vector<Order>` grows and `Order(Order&&)` is not `noexcept` | Elements are copied, not moved |

### Explanation
A reference capture or a view does not keep its object alive. Reallocation frees the old buffer, so pointers into a vector die; map and list nodes stay where they are. During growth `std::vector` moves elements only if the move constructor can't throw.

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

# 5 · Vocabulary types and zero-copy text
`optional`, `variant` and `string_view` say what a function returns without extra allocations.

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

## Check: vocabulary types
id: views_check
difficulty: medium
minutes: 4
concepts: optional, variant, string_view, from_chars

Fill in the results.

### Blanks
```cpp
std::optional<int> o; std::cout << o.value_or(-1);                         // [[-1]]
std::variant<int, std::string> v = "x"; std::cout << v.index();           // [[1]]
std::string_view sv = "key=value"; std::cout << sv.substr(sv.find('=') + 1);   // [[value]]
int n = 0; std::string_view t = "42ms";
auto [p, ec] = std::from_chars(t.data(), t.data() + t.size(), n);
std::cout << n << (p == t.data() + t.size());                              // [[420]]
```

### Explanation
`value_or` supplies a default for an empty optional. A string literal converts to the `std::string` alternative, index 1. `substr` on a view is another view. `from_chars` parsed 42 and stopped at `m`, so the pointer check fails.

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

# 6 · Templates, concepts and ranges
Write one function for many types and compose lazy pipelines.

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

## Check: templates and ranges
id: generic_check
difficulty: medium
minutes: 4
concepts: templates, concepts, ranges views

Fill in the results.

### Blanks
```cpp
template <class T> T twice(T x) { return x + x; }
std::cout << twice(21) << twice(std::string("ab"));                         // [[42abab]]

template <std::integral T> bool odd(T x) { return x % 2; }
// odd(3.5) does not compile: double doesn't satisfy [[std::integral|integral]]

int calls = 0;
auto view = std::views::iota(1, 100)
          | std::views::filter([&](int x) { ++calls; return x % 3 == 0; })
          | std::views::take(2);
for (int x : view) {}
std::cout << calls;                                                         // [[9]]
```

### Explanation
A template is stamped out once per argument type. A concept turns a confusing error deep inside the template into one at the call site. Views are lazy, but not minimal: after yielding 3 and 6 the loop still increments the `take` iterator once, which advances the filter to 9 before the count hits zero. Side effects in a view predicate run more often than you expect.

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

# 7 · Errors and concurrency
Threads, atomics and typed errors.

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

## Count with worker threads
id: parallel_histogram
difficulty: medium
minutes: 25
concepts: std::thread, jthread, data races, sharding

Count how many values fall into each of `buckets` equal-width buckets over `[0, limit)` (`bucket = value * buckets / limit`), using `workers` threads. Values are in `[0, limit)`. There can be 20 000 000 values.

Give each thread its own slice of the input and its own count array, and add the arrays after joining. One shared array with a mutex serializes the threads, and plain `++counts[b]` from several threads is a data race.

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

# 8 · C++26 by experiment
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

# 9 · Project · A limit order book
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
