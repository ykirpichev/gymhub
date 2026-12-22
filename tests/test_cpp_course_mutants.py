"""Every lab of the C++ course rejects plausible wrong solutions.

Each entry edits the lab's reference solution: old text, new text, and so on in pairs. A name that starts with
`compile:` must not compile, and one that starts with `slow:` or `hang:` may run out of time.
"""

import re
import shutil

import pytest

from gymhub import courses, packages
from gymkit import cpp, runner
from gymkit.gym import load_gym

MUTANTS = {
    "page_count": {
        "rounding up overflows": ("total / per_page;\n    long long rest", "(total + per_page - 1) / per_page - (total % per_page != 0);\n    long long rest"),
        "an even division leaves an empty last page": ("total == 0 ? 0 : per_page", "0"),
        "no results still make a page": ("return {full, total == 0 ? 0 : per_page}", "return {total == 0 ? 1 : full, total == 0 ? 0 : per_page}"),
    },
    "status_class": {
        "follows every 3xx": ('case 2: return "ok";', 'case 2: return "ok";\n        case 3: return "follow";'),
        "retries every 5xx": ('case 2: return "ok";', 'case 2: return "ok";\n        case 5: return "retry";'),
        "600 is a failure": ("code > 599", "code > 600"),
        "forgets 408": ("case 408: ", ""),
    },
    "luhn_valid": {
        "doubles from the left": ("std::size_t i = s.size(); i-- > 0;", "std::size_t i = 0; i < s.size(); ++i"),
        "spaces count as digits": ("if (c == ' ') continue;", "if (c == ' ') { ++digits; continue; }"),
        "accepts one digit": ("digits >= 2 && ", ""),
        "skips letters": ("return false;", "continue;"),
        "10 stays 10": ("if (d > 9)", "if (d > 10)"),
    },
    "longest_outage": {
        "returns the last of equal outages": ("run > best", "run >= best && run > 0"),
        "a missing response counts as running": ("checks[i] == 0 || ", ""),
        "every code from 400 up is a failure": ("checks[i] / 100 == 5", "checks[i] >= 400"),
        "adds up separate outages": ("failed ? run + 1 : 0", "failed ? run + 1 : run"),
        "returns the end of the outage": (" - run + 1;", ";"),
        "misses an outage that lasts until the end": ("i < checks.size()", "i + 1 < checks.size()"),
    },
    "clamp_all": {
        "changes a copy": ("for (int& x", "for (int x"),
        "counts values on the limit": ("if (y != x)", "if (x <= lo || x >= hi)"),
        "ignores the upper limit": ("(x > hi ? hi : x)", "x"),
    },
    "parse_port": {
        "accepts a leading zero": (" || s[0] == '0'", ""),
        "65535 is out of range": ("value <= 65535", "value < 65535"),
        "int overflows on long input": ("s.empty() || s.size() > 5 ||", "s.empty() ||", "long long value", "int value"),
        "stops at the first bad character": ("if (c < '0' || c > '9') return -1;", "if (c < '0' || c > '9') break;"),
    },
    "append_levels": {
        "keeps the levels before a bad part": ("added.push_back(level);", "added.push_back(level);\n        levels.push_back(level);",
                                               "for (int level : added) levels.push_back(level);", ""),
        "loses the last level": ("i <= line.size()", "i < line.size()"),
        "skips empty parts": ("int level = parse_level(part);", "if (part.empty()) continue;\n        int level = parse_level(part);"),
        "accepts a leading zero": ("if (s.size() > 1 && s[0] == '0') return -1;", ""),
        "a long number overflows": ("s.empty() || s.size() > 3", "s.empty()"),
        "accepts 101": ("value <= 100", "value <= 101"),
    },
    "catch_bugs": {
        "only tests the examples": ("""        {",", ',', {"", ""}},
""", "", """        {",x", ',', {"", "x"}},
        {"one", ',', {"one"}},
        {"a:b,c:d", ':', {"a", "b,c", "d"}},
        {" a , b ", ',', {" a ", " b "}},
        {"x,y,x,y", ',', {"x", "y", "x", "y"}},
        {"1,2,3,4,5,6,7,8,9,10", ',', {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10"}},
""", ""),
        "never tests another separator": ("""        {"a:b,c:d", ':', {"a", "b,c", "d"}},
""", ""),
        "compares only the number of pieces": ("split(c.line, c.sep) != c.want", "split(c.line, c.sep).size() != c.want.size()"),
        "never fails": ("return false;", "return true;"),
    },
    "repair_averages": {
        "drops the last, smaller group": ("from < samples.size(); from += step", "from + step <= samples.size(); from += step"),
        "the unsigned subtraction wraps": ("from < samples.size(); from += step", "from <= samples.size() - step; from += step"),
        "reads past the last sample": ("std::min(from + step, samples.size())", "from + step"),
        "the sum overflows": ("long long sum", "int sum"),
        "drops the fraction": ("static_cast<double>(sum) / static_cast<double>(to - from)", "sum / static_cast<long long>(to - from)"),
        "divides by an unsigned count": ("static_cast<double>(sum) / static_cast<double>(to - from)", "static_cast<double>(sum / (to - from))"),
        "divides a short group by the full size": (
            "averages.push_back(mean(samples, from, std::min(from + step, samples.size())));",
            "std::size_t to = std::min(from + step, samples.size());\n"
            "        averages.push_back(mean(samples, from, to) * static_cast<double>(to - from) / size);"),
    },
    "format_duration": {
        "no padding": ("std::setfill('0')", "std::setfill(' ')"),
        "negating the smallest value overflows": ("unsigned long long a = ms < 0 ? 0ULL - static_cast<unsigned long long>(ms) : ms;", "long long a = ms < 0 ? -ms : ms;"),
        "hours wrap after a day": ("a / 3600000 <<", "a / 3600000 % 24 <<"),
        "loses the sign": ("if (ms < 0) out << '-';", ""),
    },
    "query_param": {
        "matches the end of a longer name": ("if (name == key)", "if (name.ends_with(key))"),
        "reads the fragment": ("query = url.substr(q + 1, end == std::string::npos ? std::string::npos : end - q - 1)", "query = url.substr(q + 1)"),
        "a name without a value is missing": ('eq == std::string::npos ? "" :', 'eq == std::string::npos ? "-" :'),
        "finds a query inside the fragment": (" || q > end", ""),
        "cuts the value at its last equals sign": ("part.substr(eq + 1)", "part.substr(part.rfind('=') + 1)"),
    },
    "wrap_text": {
        "forgets the last line": ("if (!line.empty()) lines.push_back(line);", ""),
        "forgets the space when measuring": ("line.size() + 1 + w.size()", "line.size() + w.size()"),
        "a full line is too long": ("<= static_cast<std::size_t>(width)", "< static_cast<std::size_t>(width)"),
        "a long word leaves an empty line before it": ("if (line.empty()) {", "if (line.empty() && w.size() <= static_cast<std::size_t>(width)) {"),
    },
    "tidy_settings": {
        "splits at the last equals sign": ("std::size_t eq = out.find('=');", "std::size_t eq = out.rfind('=');"),
        "treats a comment as a setting": (" && line[0] != '#'", ""),
        "leaves a space after an empty value": ("if (!value.empty()) out", "out"),
        "aligns only with the lines above": ("        lines.push_back(line);", "        if (is_setting(line)) {\n            std::string key = trim(line.substr(0, line.find('=')));\n"
                                             "            line = key + std::string(width - key.size(), ' ') + line.substr(line.find('='));\n        }\n        lines.push_back(line);",
                                             "std::string key = trim(out.substr(0, eq));", "std::string key = out.substr(0, eq);",
                                             "key.append(width - key.size(), ' ');", ""),
        "drops empty lines": ("        lines.push_back(line);", "        if (!line.empty()) lines.push_back(line);"),
        "keeps tabs": ('first_not_of(" \\t")', 'first_not_of(" ")', 'last_not_of(" \\t")', 'last_not_of(" ")'),
        "measures the key with its spaces": ("trim(line.substr(0, line.find('='))).size()", "line.find('=')"),
    },
    "rotate_left": {
        "k larger than n": ("k %= n;", ""),
        "divides by zero when empty": ("if (n == 0) return;", ""),
        "rotates right": ("reverse(data, data + k);\n    reverse(data + k, data + n);", "reverse(data, data + (n - k));\n    reverse(data + (n - k), data + n);"),
    },
    "copy_tile": {
        "always copies forwards": ("std::less<const int*>{}(src, dst)", "false"),
        "always copies backwards": ("std::less<const int*>{}(src, dst)", "true"),
        "mixes up the strides": ("dst[r * dst_stride + c] = src[r * src_stride + c];\n    } else", "dst[r * src_stride + c] = src[r * src_stride + c];\n    } else",
                                 "++c) dst[r * dst_stride + c]", "++c) dst[r * src_stride + c]"),
    },
    "fix_sorted_insert": {
        "writes past the end when full": ("        --n;                                   // the largest value makes room\n", ""),
        "cap 0": ("cap == 0 || ", ""),
        "drops the first value": ("while (i > 0 &&", "while (i > 1 &&"),
        "never replaces the largest": ("if (cap == 0 || data[cap - 1] <= x) return cap;", "return cap;"),
    },
    "merge_late": {
        "ignores the capacity": ("if (m > cap - n) return n;", ""),
        "refuses an exact fit": ("m > cap - n", "m >= cap - n"),
        "adds what fits": ("if (m > cap - n) return n;", "if (m > cap - n) m = cap - n;"),
        "stops when the buffer is used up": ("while (j > 0)", "while (i > 0 && j > 0)"),
        "reads before the buffer": ("i > 0 && data[i - 1]", "data[i - 1]"),
        "merges from the front": ("std::size_t to = i + j - 1;\n        if (i > 0 && data[i - 1] > late[j - 1]) {\n            data[to] = data[i - 1];\n            --i;",
                                  "std::size_t to = n + m - i - j;\n        if (i > 0 && data[n - i] < late[m - j]) {\n            data[to] = data[n - i];\n            --i;",
                                  "data[to] = late[j - 1];", "data[to] = late[m - j];"),
        "returns the number added": ("return n + m;", "return m;"),
    },
    "token_bucket": {
        "drops fractions of a token": ("milli_ + std::min(elapsed, to_full) * rate_)", "milli_ + std::min(elapsed, to_full) * rate_ / 1000 * 1000)"),
        "overflows after a long pause": ("std::min(elapsed, to_full) * rate_", "elapsed * rate_"),
        "charges a refused request": ("if (milli_ < cost * 1000) return false;", "if (milli_ < cost * 1000) { milli_ = 0; return false; }"),
        "starts empty": ("milli_(cap_)", "milli_(0)"),
        "a refused call loses the clock": ("        last_ = now_ms;\n", "", "milli_ -= cost * 1000;", "milli_ -= cost * 1000;\n        last_ = now_ms;"),
    },
    "semver_compare": {
        "compares identifiers as text": ("if (na && nb) return std::stoll(a) <=> std::stoll(b);", ""),
        "a release sorts first": ("return b.pre.size() <=> a.pre.size();", "return a.pre.size() <=> b.pre.size();"),
        "build metadata matters": ("text.substr(0, text.find('+'))", "text"),
        "numbers sort after words": ("less : std::strong_ordering::greater", "greater : std::strong_ordering::less"),
        "ignores extra identifiers": ("return a.pre.size() <=> b.pre.size();\n    }", "return std::strong_ordering::equal;\n    }"),
    },
    "scoreboard": {
        "keeps the latest score": ("score > entries_[i].score", "score != entries_[i].score"),
        "an equal score counts as a change": ("score > entries_[i].score", "score >= entries_[i].score"),
        "ignores the names of equal scores": ("return a.name < b.name;", "return false;"),
        "never removes anyone": ("if (entries_.size() > capacity_) entries_.pop_back();", ""),
        "reports a change when the new entry left": ("return i < capacity_;", "return true;"),
        "adds a name twice": ("entries_[i].name != name", "(entries_[i].name != name || entries_[i].score < score)"),
    },
    "dedupe_ids": {
        "sorts the ids": ("    return out;", "    std::sort(out.begin(), out.end());\n    return out;"),
        "slow: searches the output for each id": ("if (seen.insert(id).second)", "if (std::find(out.begin(), out.end(), id) == out.end())"),
        "only drops neighbours": ("if (seen.insert(id).second)", "if (out.empty() || out.back() != id)"),
    },
    "word_freq": {
        "keeps case": ("for (char& c : word) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));", ""),
        "ties in any order": ("a.second != b.second ? a.second > b.second : a.first < b.first", "a.second > b.second"),
        "asks for more words than there are": ("std::min<std::size_t>(ranked.size(), static_cast<std::size_t>(k))", "static_cast<std::size_t>(k)"),
        "ties in reverse": ("a.first < b.first", "a.first > b.first"),
    },
    "top_k_latency": {
        "keeps the fastest": ("std::greater<int>>", "std::less<int>>"),
        "fastest first": ("    std::reverse(out.begin(), out.end());\n", ""),
        "keeps one too few": ("> k) heap.pop()", ">= k) heap.pop()"),
    },
    "lru_cache": {
        "a hit doesn't count as use": ("        items_.splice(items_.begin(), items_, it->second);\n        return it->second->second;", "        return it->second->second;"),
        "an update doesn't count as use": ("            items_.splice(items_.begin(), items_, it->second);\n            return;", "            return;"),
        "evicted keys stay in the index": ("            index_.erase(items_.back().first);\n", ""),
        "holds one entry too many": ("> capacity_", "> capacity_ + 1"),
    },
    "flow_totals": {
        "hashes one direction like the other": ("std::uint64_t{f.src} << 32 | f.dst", "std::uint64_t{f.src} + f.dst"),
        "leaves the ports out of the hash": ("std::uint64_t{f.src_port} << 24 | std::uint64_t{f.dst_port} << 8 | f.protocol", "f.protocol"),
        "equality forgets the protocol": (" &&\n           a.protocol == b.protocol", ""),
        "totals overflow an int": ("out[it->second].second += p.bytes;", "out[it->second].second = static_cast<int>(static_cast<unsigned>(out[it->second].second) + p.bytes);"),
    },
    "fix_expand_jobs": {
        "keeps a reference into the growing vector": ("const std::string job = order[i].job;", "const std::string& job = order[i].job;"),
        "a job can repeat": ("if (seen.insert(next).second) ", "if (order.size() < 1000) "),
        "blames the target for everything": ("order.push_back({next, job})", "order.push_back({next, target})"),
        "the target can be added again": ("seen{target}", "seen"),
    },
    "room_bookings": {
        "checks only the ends of the new booking": ("if (after != bookings_.begin() && std::prev(after)->second.end > start) return false;", "if (who(start) || who(end - 1)) return false;"),
        "bookings can't touch": ("bookings_.lower_bound(end)", "bookings_.upper_bound(end)"),
        "the last minute counts": ("last.end <= minute", "last.end < minute"),
        "misses the first minute": ("bookings_.upper_bound(minute)", "bookings_.lower_bound(minute)"),
        "a cancelled id stays taken": ("        start_of_.erase(found);\n", ""),
        "takes an id twice": (" || start_of_.contains(id)", ""),
        "slow: searches all bookings": ("        auto after = bookings_.upper_bound(minute); ", "        for (const auto& [start, b] : bookings_) if (start <= minute && minute < b.end) return b.id;\n        auto after = bookings_.upper_bound(minute); "),
    },
    "make_alarm": {
        "captures a dead local": ("return [cut = baseline + 2](auto x)", "int cut = baseline + 2;\n    return [&cut](auto x)"),
        "takes whole numbers only": ("(auto x)", "(int x)"),
        "alarms on the threshold": ("x > cut", "x >= cut"),
    },
    "latency_buckets": {
        "a sample on the bound goes one up": ("std::lower_bound", "std::upper_bound"),
        "no overflow bucket": ("        ++counts[it - bounds.begin()];", "        if (it != bounds.end()) ++counts[it - bounds.begin()];"),
        "slow: walks the bounds": ("std::lower_bound(bounds.begin(), bounds.end(), x)", "std::find_if(bounds.begin(), bounds.end(), [x](int b) { return x <= b; })"),
    },
    "range_totals": {
        "sums overflow an int": ("prefix[i + 1] = prefix[i] + bytes[i]", "prefix[i + 1] = static_cast<int>(static_cast<unsigned>(prefix[i]) + bytes[i])"),
        "includes day r": ("prefix[r] - prefix[l]", "prefix[std::min<std::size_t>(r + 1, bytes.size())] - prefix[l]"),
        "slow: adds up every range": ("out.push_back(prefix[r] - prefix[l]);", "{ long long t = 0; for (int i = l; i < r; ++i) t += bytes[i]; out.push_back(t); }"),
    },
    "erase_expired": {
        "keeps a session that expires now": ("s.second <= now", "s.second < now"),
        "never shrinks the vector": ("sessions.erase(std::remove_if", "(std::remove_if", "s.second <= now; }),\n                   sessions.end());", "s.second <= now; }));"),
        "slow: erases one at a time": ("""    sessions.erase(std::remove_if(sessions.begin(), sessions.end(),
                                  [now](const auto& s) { return s.second <= now; }),
                   sessions.end());""", """    for (auto it = sessions.begin(); it != sessions.end();)
        it = it->second <= now ? sessions.erase(it) : it + 1;"""),
    },
    "merge_intervals": {
        "touching windows stay apart": ("start <= out.back().second", "start < out.back().second"),
        "the later window sets the end": ("std::max(out.back().second, end)", "end"),
        "forgets to sort": ("    std::sort(windows.begin(), windows.end());\n", ""),
    },
    "rank_by": {
        "equal rows change places": ("std::stable_sort", "std::sort"),
        "slowest first": ("std::get<2>(a)) < std::tie(std::get<1>(a), std::get<2>(b))", "std::get<2>(b)) < std::tie(std::get<1>(a), std::get<2>(a))"),
        "ignores the time": ("std::tie(std::get<1>(b), std::get<2>(a)) < std::tie(std::get<1>(a), std::get<2>(b))", "std::get<1>(b) < std::get<1>(a)"),
    },
    "p99": {
        "rounds the rank down": ("(p * n + 99) / 100", "std::max(1LL, p * n / 100)"),
        "off by one": ("ms.begin() + (rank - 1), ms.end()", "ms.begin() + std::min(rank, n - 1), ms.end()", "ms[rank - 1]", "ms[std::min(rank, n - 1)]"),
        "forgets to sort": ("        std::nth_element(ms.begin(), ms.begin() + (rank - 1), ms.end());\n", ""),
    },
    "account_report": {
        "forgets to sort": ("    std::sort(sorted.begin(), sorted.end());\n", ""),
        "includes the end": ("last = position(to)", "last = position(to + 1)"),
        "adds up in int": ("before.push_back(before.back() + cents)", "before.push_back(static_cast<int>(before.back() + cents))"),
        "misses payments at the start": ("first = position(from)", "first = position(from + 1)"),
        "accepts a reversed question": ("if (to <= from)", "if (to == from)"),
        "one amount late": ("before[last] - before[first]", "before[last] - before[std::min<long long>(first + 1, last)]"),
        "slow: reads all payments": ("        auto first = position(from), last = position(to);\n        out.push_back({last - first, before[last] - before[first]});", "        long long count = 0, sum = 0;\n        for (const auto& [time, cents] : payments) if (from <= time && time < to) ++count, sum += cents;\n        out.push_back({count, sum});"),
    },
    "hop_counts": {
        "depth first": ("std::queue<int> q;", "std::vector<int> q;", "q.push(source)", "q.push_back(source)", "q.front()", "q.back()", "q.pop()", "q.pop_back()", "q.push(w)", "q.push_back(w)"),
        "calls go both ways": ("adj[a].push_back(b);", "{ adj[a].push_back(b); adj[b].push_back(a); }"),
        "unreachable is 0": ("return hops;", "for (int& h : hops) if (h < 0) h = 0;\n    return hops;"),
    },
    "link_groups": {
        "counts a repeated link twice": ("            if (ra == rb) continue;\n", "            if (ra == rb) { size[ra] += size[rb]; continue; }\n"),
        "links the nodes, not their groups": ("int ra = find(a), rb = find(b);", "int ra = a, rb = b;"),
        "reads the size of the node": ("size[find(a)]", "size[a]"),
        "slow: relabels every member": ("            if (size[ra] < size[rb]) std::swap(ra, rb);\n            parent[rb] = ra;", "            for (int& p : parent) if (p == rb) p = ra;"),
    },
    "live_counts": {
        "includes second r": ("prefix(y) - prefix(x)", "prefix(std::min<long long>(y + 1, n)) - prefix(x)", "#include <array>", "#include <algorithm>\n#include <array>"),
        "ignores corrections": ("tree[i] += y;", "tree[i] += y > 0 ? y : 0;"),
        "totals overflow an int": ("prefix(y) - prefix(x)", "static_cast<int>(static_cast<unsigned>(prefix(y) - prefix(x)))"),
        "slow: adds up the range": ("i <= n; i += i & -i) tree[i] += y;", "i <= x + 1; ++i) tree[i] += y;", "i > 0; i -= i & -i)", "i > 0; --i)"),
    },
    "failing_links": {
        "counts before the failure": ("        out[k] = parts.count();\n        const auto& [a, b] = links[failures[k]];\n        parts.unite(a, b);", "        const auto& [a, b] = links[failures[k]];\n        parts.unite(a, b);\n        out[k] = parts.count();"),
        "starts with all links": ("if (!fails[i]) ", ""),
        "starts without any link": ("if (!fails[i]) ", "if (false && !fails[i]) "),
        "every link joins two parts": ("if (a == b) return;", "if (a == b) { --count_; return; }"),
        "connects the members": ("        a = find(a);\n        b = find(b);\n        if (a == b) return;", "        if (find(a) == find(b)) return;"),
        "slow: long chains": ("            parent_[x] = parent_[parent_[x]];\n", "", "if (size_[a] < size_[b]) std::swap(a, b);", "if (size_[a] > size_[b]) std::swap(a, b);"),
        "slow: counts the roots each time": ("int count() const { return count_; }", "int count() const {\n        int roots = 0;\n        for (std::size_t i = 0; i < parent_.size(); ++i) roots += parent_[i] == static_cast<int>(i);\n        return roots;\n    }"),
    },
    "critical_tasks": {
        "ignores the time after a task": ("before[v] + minutes[v] + after[v] == length", "before[v] + minutes[v] == length"),
        "ignores the time before a task": ("before[v] + minutes[v] + after[v] == length", "minutes[v] + after[v] == length"),
        "keeps the last chain, not the longest": ("before[w] = std::max(before[w], finish)", "before[w] = finish"),
        "totals overflow an int": ("std::vector<long long> before(n, 0);", "std::vector<int> before(n, 0);", "std::max(before[w], finish)", "static_cast<int>(std::max<long long>(before[w], finish))"),
        "does not notice a cycle": ("    if (order.size() < n) return {};\n", "    for (std::size_t v = 0; v < n; ++v)\n        if (waits_for[v] > 0) order.push_back(static_cast<int>(v));\n"),
        "trusts the numbers as an order": ("    std::vector<long long> before(n, 0); ", "    std::sort(order.begin(), order.end());\n    std::vector<long long> before(n, 0); "),
        "slow: repeats until nothing changes": ("    for (int v : order) {\n        const long long finish = before[v] + minutes[v];\n        length = std::max(length, finish);\n        for (int w : needed_by[v]) before[w] = std::max(before[w], finish);\n    }", "    for (bool changed = true; changed;) {\n        changed = false;\n        for (std::size_t v = 0; v < n; ++v) {\n            const long long finish = before[v] + minutes[v];\n            length = std::max(length, finish);\n            for (int w : needed_by[v])\n                if (before[w] < finish) before[w] = finish, changed = true;\n        }\n    }"),
    },
    "cheapest_route": {
        "keeps the first route found": ("if (d + cost < dist[w])", "if (dist[w] == INF)"),
        "totals overflow an int": ("dist[w] = d + cost;", "dist[w] = static_cast<int>(static_cast<unsigned>(d) + cost);"),
        "links go both ways": ("adj[a].push_back({b, cost});", "{ adj[a].push_back({b, cost}); adj[b].push_back({a, cost}); }"),
        "unreachable stays infinite": ("    for (auto& d : dist) if (d == INF) d = -1;\n", ""),
    },
    "deploy_order": {
        "any valid order": ("std::greater<int>> ready", "std::less<int>> ready"),
        "returns part of an order for a cycle": ("    if (static_cast<int>(order.size()) != n) return {};\n", ""),
        "a repeated pair blocks forever": ("        next[a].push_back(b);", "        if (next[a].empty() || next[a].back() != b) next[a].push_back(b);"),
        "reverses the pairs": ("next[a].push_back(b);\n        ++indegree[b];", "next[b].push_back(a);\n        ++indegree[a];"),
    },
    "diff_cost": {
        "swaps insert and delete": ("std::min({prev[j] + del, cur[j - 1] + ins, keep})", "std::min({prev[j] + ins, cur[j - 1] + del, keep})"),
        "charges for an identical line": ("a[i - 1] == b[j - 1] ? 0 : sub", "sub"),
        "first column is free": ("cur[0] = static_cast<long long>(i) * del;", "cur[0] = 0;"),
        "always replaces": ("std::min({prev[j] + del, cur[j - 1] + ins, keep})", "keep"),
    },
    "split_shards": {
        "a stage can be smaller than its largest layer": (" - 1;   // fails", " / 2;   // fails"),
        "one stage too many": ("stages_needed(mid) <= k", "stages_needed(mid) <= k + 1"),
        "even split": ("    long long lo = *std::max_element", "    if (k > 1) { long long best = 0, load = 0; std::size_t per = (costs.size() + k - 1) / k; for (std::size_t i = 0; i < costs.size(); ++i) { if (i % per == 0) load = 0; load += costs[i]; best = std::max(best, load); } return best; }\n    long long lo = *std::max_element"),
        "the sum overflows an int": ("costs.end(), 0LL)", "costs.end(), 0U)"),
    },
    "find_all": {
        "misses overlaps": ("            k = border[k - 1];                 // keep", "            k = 0;                 // keep"),
        "falls back to zero": ("while (k > 0 && text[i] != pattern[k]) k = border[k - 1];", "if (k > 0 && text[i] != pattern[k]) k = 0;"),
        "slow: compares at every position": ("    const std::size_t m = pattern.size();\n", "    const std::size_t m = pattern.size();\n    if (m) { std::vector<std::size_t> out; for (std::size_t i = 0; i + m <= text.size(); ++i) { std::size_t j = 0; while (j < m && text[i + j] == pattern[j]) ++j; if (j == m) out.push_back(i); } return out; }\n"),
        "returns where a match ends": ("i + 1 - m", "i"),
    },
    "connection_pool": {
        "a lease keeps the waiting connections open": ("Lease(std::weak_ptr<Waiting> home", "Lease(std::shared_ptr<Waiting> home", "std::weak_ptr<Waiting> home_;", "std::shared_ptr<Waiting> home_;", "std::shared_ptr<Waiting> waiting = home_.lock()", "std::shared_ptr<Waiting> waiting = home_"),
        "forgets the connection when the pool is gone": ("            conn_close(id);                       // the pool is gone\n", ""),
        "lends the one returned first": ("id = waiting_->ids.back();\n            waiting_->ids.pop_back();", "id = waiting_->ids.front();\n            waiting_->ids.erase(waiting_->ids.begin());"),
        "the source still returns it": (": home_(std::move(other.home_)), id_(std::exchange(other.id_, 0)) {}", ": home_(other.home_), id_(other.id_) {}"),
        "a move forgets the target's connection": ("        if (this != &other) {\n            give_back();\n", "        if (this != &other) {\n"),
        "a move to itself returns the connection": ("if (this != &other) {", "if (true) {"),
        "opens one too many": ("opened_ < limit_", "opened_ <= limit_"),
        "leaves the waiting ones open": ("        for (int id : ids) conn_close(id);\n", ""),
    },
    "undo_history": {
        "reverts a group from the front": ("for (std::size_t i = actions_.size(); i-- > 0;) actions_[i]->revert();", "for (std::size_t i = 0; i < actions_.size(); ++i) actions_[i]->revert();"),
        "keeps the undone steps after a new action": ("        undone_.clear();\n", ""),
        "forgets the newest step at the limit": ("done_.pop_front()", "done_.pop_back()"),
        "ignores the limit": ("        if (done_.size() > limit_) done_.pop_front();\n", ""),
        "an empty group is a step": ("depth_ == 0 && !group_->empty()", "depth_ == 0"),
        "an inner end closes the group": ("        --depth_;\n", "        depth_ = 0;\n", "if (depth_ == 0 && !group_->empty()) remember", "if (group_ && !group_->empty()) remember"),
        "an inner begin starts a new group": ("if (depth_ == 0) group_", "group_"),
        "applies a group only at its end": ("        action->apply();\n", "        if (depth_ == 0) action->apply();\n", "!group_->empty()) remember", "!group_->empty()) group_->apply(), remember"),
    },
    "message_template": {
        "views of the caller's text": ("        result.text_ = source;\n", "        result.source_ = source;\n", "std::string_view(text_).substr", "source_.substr", "    std::string text_;\n", "    std::string_view source_;\n"),
        "views of its own text": ("        return result;\n", "        result.source_ = result.text_;\n        return result;\n", "std::string_view(text_).substr", "source_.substr", "    std::string text_;\n", "    std::string text_;\n    std::string_view source_;\n"),
        "a single closing brace is text": ("                if (c == '}' || close", "                if (c == '}') { ++i; continue; }\n                if (close"),
        "cuts long values": ("out += it->second;", "out += part.width ? it->second.substr(0, part.width) : it->second;"),
        "aligns to the right": ("            out += it->second;\n            if (it->second.size() < part.width) out.append(part.width - it->second.size(), ' ');", "            if (it->second.size() < part.width) out.append(part.width - it->second.size(), ' ');\n            out += it->second;"),
        "accepts leading zeros": ("digits[0] < '1'", "digits[0] < '0'"),
        "ignores what follows the width": (" || stop != last", ""),
        "ignores a width that is too large": ("error != std::errc{} || stop != last || width > 999", "stop != last"),
        "a missing value is empty": ("return std::nullopt;\n            out +=", "continue;\n            out +="),
        "a placeholder needs no name": ("        if (name.empty()) return std::nullopt;\n", ""),
        "reports the end of the placeholder": ("if (!field) return i;", "if (!field) return close;"),
    },
    "runs_by": {
        "every element is a run": ("            if (!(std::invoke(key_, *it) == key)) break;", "            break;"),
        "leaves out the last run": ("return first_ == std::ranges::end(*runs_->range_);", "return next_ == std::ranges::end(*runs_->range_);"),
        "searches the end of each run twice": ("*first_), first_, next_};", "*first_), first_, runs_->end_of_run(first_)};"),
        "calls key in advance": (": range_(&range), key_(std::move(key)) {}", ": range_(&range), key_(std::move(key)) { for (auto&& x : range) std::invoke(key_, x); }"),
        "it++ returns the new position": ("            ++*this;\n            return old;", "            ++*this;\n            old = *this;\n            return old;"),
        "a run ends one element early": ("        return it;\n    }\n\n    R* range_;", "        Position before = first;\n        for (Position next = first; ++next != it;) before = next;\n        return ++first == it ? it : before;\n    }\n\n    R* range_;"),
        "compile: the key is a reference": ("std::remove_cvref_t<std::invoke_result_t<Key&, std::ranges::range_reference_t<R>>>", "std::invoke_result_t<Key&, std::ranges::range_reference_t<R>>"),
        "compile: needs random access": ("for (++it; it != last; ++it)", "for (it = it + 1; it != last; ++it)"),
    },
    "backup_plan": {
        "seven days old is still recent": ("< ch::days{7}", "<= ch::days{7}"),
        "a year has 365 days": ("today.year() / today.month() - month < ch::months{12}", "ch::sys_days{today} - ch::sys_days{b.date} < ch::days{365}"),
        "counts the same month of last year": ("< ch::months{12}", "<= ch::months{12}"),
        "keeps the oldest of the month": ("std::max(it->second, b.date)", "std::min(it->second, b.date)"),
        "the databases share a month": ("newest.try_emplace({b.database, ", "newest.try_emplace({\"\", ", "newest.at({b.database, ", "newest.at({\"\", "),
        "accepts February 30": ("    if (!when.ok()) return std::nullopt;\n", ""),
        "accepts a missing name": ("name.size() < 1 + date_size", "name.size() < date_size"),
        "forgets the months without recent backups": ("recent || (within_a_year && ", "recent || (within_a_year && today.month() == b.date.month() && "),
        "ignores empty lines silently": ("            ++ignored;", "            if (!line.empty()) ++ignored;"),
    },
    "roll_out": {
        "undoes the first step first": ("std::size_t k = i; k-- > 0;", "std::size_t k = 0; k < i; ++k"),
        "undoes the failed step too": ("std::size_t k = i; k-- > 0;", "std::size_t k = i + 1; k-- > 0;"),
        "stops when an undo fails": ("problem->message;\n", "problem->message;\n                break;\n"),
        "forgets what an undo threw": ("report += \" | cannot undo \" + steps[k].name + \": \" + problem->message;", ""),
        "two calls": ("max_calls = 3", "max_calls = 2"),
        "four calls": ("max_calls = 3", "max_calls = 4"),
        "repeats every error": ("failure && failure->temporary && ", "failure && "),
        "repeats an undo": ("problem = attempt(steps[k].undo)", "problem = attempt_with_retries(steps[k].undo)"),
        "catches the base class by value": ("catch (const std::exception& e)", "catch (std::exception e)"),
        "only standard exceptions": ("    } catch (...) {\n        return Failure{\"unknown error\"};\n", ""),
        "calls an empty undo": ("            if (!steps[k].undo) continue;\n", ""),
    },
    "kv_session": {
        "an inner commit forgets the changes": ("        if (begins_.empty()) undo_.clear();", "        undo_.clear();"),
        "commit ends all transactions": ("        begins_.pop_back();                                   // the notes now belong to the outer one\n", "        begins_.clear();\n"),
        "rollback ends all transactions": ("        while (undo_.size() > begins_.back()) {", "        while (!undo_.empty()) {"),
        "goes back in the wrong order": ("            auto [key, old] = std::move(undo_.back());\n            undo_.pop_back();", "            auto [key, old] = std::move(undo_[begins_.back()]);\n            undo_.erase(undo_.begin() + static_cast<std::ptrdiff_t>(begins_.back()));"),
        "rollback forgets the counts": ("            write(key, std::move(old));", "            if (old) data_[key] = *old; else data_.erase(key);"),
        "rollback leaves new keys": ("            write(key, std::move(old));", "            if (old) write(key, std::move(old));"),
        "rollback without a transaction is silent": ("session.rollback() ? \"\" : \"no transaction\\n\"", "session.rollback() ? \"\" : \"\""),
        "extra words are fine": ("name == \"get\" && arguments == 1", "name == \"get\" && arguments >= 1"),
        "slow: count looks at every key": ("        auto it = keys_with_.find(value);\n        return it == keys_with_.end() ? 0 : it->second;", "        int n = 0;\n        for (const auto& item : data_) n += item.second == value;\n        return n;"),
        "slow: begin copies the data": ("    void begin() { begins_", "    std::vector<std::unordered_map<std::string, std::string>> copies_;\n    void begin() { copies_.push_back(data_); if (copies_.size() > 1) copies_.erase(copies_.begin()); begins_"),
    },
    "load_once": {
        "only finished pages are in the map": ("        const std::shared_ptr<Page> page = it->second = std::make_shared<Page>();\n", "        const std::shared_ptr<Page> page = std::make_shared<Page>();\n        pages_.erase(it);\n", "            page->state = State::stored;\n            ++stored_;", "            page->state = State::stored;\n            if (!pages_.contains(name)) ++stored_;\n            pages_[name] = page;"),
        "hang: loads under the lock": ("        lock.unlock();                                        // never call load_ with the lock\n", "", "        lock.lock();\n", ""),
        "hang: an error wakes nobody": ("            pages_.erase(name);                               // the next call tries again\n", "            pages_.erase(name);\n            lock.unlock();\n            std::rethrow_exception(error);\n"),
        "remembers the error": ("            pages_.erase(name);                               // the next call tries again\n", ""),
        "waiting threads load again after an error": ("            if (page->state == State::failed) std::rethrow_exception(page->error);\n", "            if (page->state == State::failed) {\n                lock.unlock();\n                return load_(name);\n            }\n"),
        "changes the type of the error": ("            if (page->state == State::failed) std::rethrow_exception(page->error);", "            if (page->state == State::failed) throw std::runtime_error(\"database is down\");", "#include <string>\n", "#include <stdexcept>\n#include <string>\n"),
        "size counts pages that are loading": ("        return stored_;", "        return pages_.size();"),
        "size isn't locked": ("        std::scoped_lock lock(mutex_);\n        return stored_;", "        return stored_;"),
        "hang: wakes one thread": ("changed_.notify_all();", "changed_.notify_one();"),
        "writes the page without the lock": ("        lock.lock();\n        if (error) {", "        if (!error) page->text = text;\n        if (!error) page->state = State::stored;\n        lock.lock();\n        if (error) {"),
    },
    "fetch_all": {
        "a thread for each address": ("std::min(urls.size(), static_cast<std::size_t>(limit))", "std::min(urls.size(), static_cast<std::size_t>(limit) + urls.size())"),
        "slow: one call at a time": ("    std::exception_ptr first_error;                           // protected by mutex\n", "    std::exception_ptr first_error;\n    std::mutex one;\n", "                contents[i] = fetch(", "                std::scoped_lock lock(one);\n                contents[i] = fetch("),
        "returns contents as they arrive": ("                contents[i] = fetch(urls[i], stop.get_token());", "                std::string text = fetch(urls[i], stop.get_token());\n                std::scoped_lock lock(mutex);\n                contents[arrived++] = text;", "    std::stop_source stop;\n", "    std::stop_source stop;\n    std::size_t arrived = 0;\n"),
        "starts calls after an error": ("while (!stop.stop_requested())", "while (true)"),
        "slow: requests no stop": ("                stop.request_stop();                          // after the error has been stored\n", ""),
        "slow: fetch gets another token": ("stop.get_token()", "std::stop_token{}"),
        "requests the stop before it stores the error": ("                std::scoped_lock lock(mutex);\n", "                stop.request_stop();\n                std::this_thread::yield();\n                std::scoped_lock lock(mutex);\n"),
        "throws the last error": ("if (!first_error) first_error", "first_error"),
        "changes the type of the error": ("    if (first_error) std::rethrow_exception(first_error);", "    try {\n        if (first_error) std::rethrow_exception(first_error);\n    } catch (const std::exception& e) {\n        throw std::runtime_error(e.what());\n    }", "#include <mutex>\n", "#include <mutex>\n#include <stdexcept>\n"),
        "other types end the program": ("catch (...)", "catch (const std::exception&)"),
        "ignores the error": ("    if (first_error) std::rethrow_exception(first_error);\n", ""),
        "two threads can get the same address": ("std::atomic<std::size_t> next{0};", "std::size_t next = 0;"),
    },
    "closest_customers": {
        "slow: compares sorted lists": ("            const std::uint64_t* row_b = bits.data() + b * words;\n            int common = 0;\n            for (std::size_t w = 0; w < words; ++w) common += std::popcount(row_a[w] & row_b[w]);\n", "            int common = 0;\n            for (auto x = sorted[a].begin(), y = sorted[b].begin(); x != sorted[a].end() && y != sorted[b].end();) {\n                if (*x < *y) ++x;\n                else if (*y < *x) ++y;\n                else ++common, ++x, ++y;\n            }\n", "        const std::uint64_t* row_a = bits.data() + a * words;\n", "", "    Pair best;\n", "    auto sorted = bought;\n    for (auto& row : sorted) {\n        std::sort(row.begin(), row.end());\n        row.erase(std::unique(row.begin(), row.end()), row.end());\n    }\n    Pair best;\n", "#include <bit>\n", "#include <algorithm>\n#include <bit>\n"),
        "slow: looks up each product": ("            const std::uint64_t* row_b = bits.data() + b * words;\n            int common = 0;\n            for (std::size_t w = 0; w < words; ++w) common += std::popcount(row_a[w] & row_b[w]);\n", "            int common = 0;\n            for (std::size_t i = 1; i < bought[b].size(); ++i) common += static_cast<int>(row_a[bought[b][i] / 64] >> (bought[b][i] % 64) & 1);\n"),
        "forgets the last word": ("(static_cast<std::size_t>(products) + 63) / 64", "static_cast<std::size_t>(products) / 64 + 1", "w < words; ++w", "w + 1 < words; ++w"),
        "shifts an int": ("std::uint64_t{1} << (p % 64)", "std::uint64_t{1} << (p % 32)"),
        "counts repeated products": ("best.common) {\n", "best.common) {\n", "bits[c * words + p / 64] |=", "bits[c * words + p / 64] +="),
        "keeps the last of equal pairs": ("common > best.common", "common >= best.common"),
        "finds no pair without common products": ("best.first < 0 || ", ""),
        "counts products in either": ("row_a[w] & row_b[w]", "row_a[w] | row_b[w]"),
        "counts different products": ("row_a[w] & row_b[w]", "~(row_a[w] ^ row_b[w])"),
    },
    "release_order": {
        "compares versions as texts": ("return a.first < b.first;", "return a.second < b.second;"),
        "the pre-release comes last": ("pre_release.empty() <=> other.pre_release.empty()", "other.pre_release.empty() <=> pre_release.empty()"),
        "the pre-release comes first by accident only": ("        if (auto c = pre_release.empty() <=> other.pre_release.empty(); c != 0) return c;\n", ""),
        "texts before numbers": ("std::variant<std::uint64_t, std::string>", "std::variant<std::string, std::uint64_t>"),
        "numbers in the pre-release are texts": ("version.pre_release.emplace_back(*n);", "version.pre_release.emplace_back(std::string(part));"),
        "equal versions are sorted by their text": ("return a.first < b.first;", "return a < b;"),
        "newest first": ("return a.first < b.first;", "return b.first < a.first;"),
        "accepts zeros at the front": (" || (text.size() > 1 && text[0] == '0')", ""),
        "refuses zeros in texts": ("            } else if (valid_part(part)) {", "            } else if (valid_part(part) && (part.size() == 1 || part[0] != '0')) {"),
        "refuses 007 in the build": ("            if (!valid_part(part)) return std::nullopt;\n        }", "            if (!valid_part(part) || (only_digits(part) && !read_number(part))) return std::nullopt;\n        }"),
        "doesn't check the build": ("            if (!valid_part(part)) return std::nullopt;\n        }", "        }", "        for (std::string_view part : split(tag.substr(plus + 1))) {\n", "        {\n"),
        "accepts empty parts": ("    return !text.empty() && std::all_of(text.begin(), text.end(), [](char c) {\n", "    return std::all_of(text.begin(), text.end(), [](char c) {\n"),
        "looks for the minus before the plus": ("tag.find('+'); plus != std::string_view::npos", "tag.find('+'); plus != std::string_view::npos && tag.find('-') > tag.size()"),
        "accepts more than three numbers": ("numbers.size() != version.numbers.size()", "numbers.size() < version.numbers.size()", "i < numbers.size()", "i < version.numbers.size()"),
        "numbers have 32 bits": ("version.numbers[i] = *n;", "version.numbers[i] = static_cast<std::uint32_t>(*n);"),
    },
    "borrow_callable": {
        "a copy points to the first FunctionRef": ("!std::is_same_v<std::remove_cvref_t<F>, FunctionRef> &&", "true &&"),
        "accepts everything": ("                 std::is_invocable_r_v<R, std::remove_reference_t<F>&, Args...>)", "                 true)"),
        "accepts any result": ("std::is_invocable_r_v<R, std::remove_reference_t<F>&, Args...>", "std::is_invocable_v<std::remove_reference_t<F>&, Args...>"),
        "accepts const objects that can't be called": ("std::is_invocable_r_v<R, std::remove_reference_t<F>&, Args...>", "std::is_invocable_r_v<R, std::remove_cvref_t<F>&, Args...>"),
        "forgets const": ("using T = std::remove_reference_t<F>; ", "using T = std::remove_cvref_t<F>; "),
        "is larger than two pointers": ("    Target target_{};\n", "    Target target_{};\n    void* extra_ = nullptr;\n"),
        "compile: copies the arguments": ("return call_(target_, std::forward<Args>(args)...);", "return call_(target_, args...);"),
        "compile: returns a result for void": ("            std::invoke(f, std::forward<Args>(args)...);      // throw the result away", "            return std::invoke(f, std::forward<Args>(args)...);"),
        "compile: copies the callable": ("static_cast<const void*>(std::addressof(callable))", "static_cast<const void*>(new T(callable))"),
    },
    "order_types": {
        "trades a part of all or nothing": ("        if (kind == Kind::all_or_nothing && !available(other, price, qty)) return false;\n", ""),
        "all or nothing looks at one price": ("            if (qty <= 0) return true;\n        }\n        return false;", "            return qty <= 0;\n        }\n        return false;"),
        "all or nothing ignores the limit": ("            if (!fits(side, price, limit)) return false;\n", ""),
        "all or nothing needs more than enough": ("if (qty <= 0) return true;", "if (qty < 0) return true;"),
        "the rest of immediate stays": ("rest > 0 && kind != Kind::immediate", "rest > 0"),
        "only_rest trades at the same price": ("        return !side.key_comp()(limit, price);", "        return !side.key_comp()(limit, price);\n    }\n    template <class Side>\n    static bool crosses(const Side& side, long long price, long long limit) {\n        return side.key_comp()(price, limit);", "!other.empty() && fits(", "!other.empty() && crosses("),
        "every change loses the place": ("price == place.price && qty <= place.order->qty", "false && qty <= place.order->qty"),
        "a larger order keeps its place": ("price == place.price && qty <= place.order->qty", "price == place.price"),
        "a changed order never trades": ("return submit(id, Kind::limit, place.side", "return submit(id, Kind::only_rest, place.side"),
        "a smaller order keeps the old total": ("            level.total -= place.order->qty - qty;\n", ""),
        "finished orders stay in the index": ("                index_.erase(maker.id);\n", ""),
        "a cancel leaves an empty level": ("        if (level->second.queue.empty()) side.erase(level);\n", ""),
        "trades at the price of the new order": ("maker.id, best->first, traded", "maker.id, limit, traded"),
        "shows one level too many": ("result.size() == levels", "result.size() > levels"),
    },
    "owned_slab": {
        "move assignment drops the old buffer": ("            slab_free(p_);\n            p_ =", "            p_ ="),
        "the source keeps its pointer": ("p_(std::exchange(other.p_, nullptr)), n_", "p_(other.p_), n_"),
        "assigning to itself frees the buffer": ("if (this != &other) ", ""),
        "the source keeps its size": ("n_(std::exchange(other.n_, 0))", "n_(other.n_)"),
        "compile: copies share the buffer": ("Slab(const Slab&) = delete;", "Slab(const Slab&) = default;"),
    },
    "fix_batcher": {
        "counts after the move": ("rows_sent_ += pending_.size();                          // read before the move\n", "", "    // and leave a known empty vector", "\n        rows_sent_ += pending_.size();"),
        "sends empty batches": ("        if (pending_.empty()) return;\n", ""),
        "longest row of the last batch only": ("        for (const std::string& row : pending_)", "        longest_sent_ = 0;\n        for (const std::string& row : pending_)"),
        "sends one row late": ("pending_.size() == limit_", "pending_.size() > limit_"),
    },
    "bounded_stack": {
        "holds one too many": ("items_.size() == capacity_", "items_.size() > capacity_"),
        "leaves the moved-from element": ("        items_.pop_back();\n", ""),
        "pops the oldest": ("std::move(items_.back()));\n        items_.pop_back();", "std::move(items_.front()));\n        items_.erase(items_.begin());"),
        "a full stack replaces the top": ("if (items_.size() == capacity_) return false;", "if (items_.size() == capacity_) { if (capacity_) items_.back() = std::move(value); return false; }"),
    },
    "ring_buffer": {
        "a popped slot stays alive": ("        slots_[head_].reset();\n        head_ = (head_ + 1) % slots_.size();\n        --size_;\n        return out;", "        head_ = (head_ + 1) % slots_.size();\n        --size_;\n        return out;"),
        "evicts the newest": ("            slots_[head_].reset();\n            head_ = (head_ + 1) % slots_.size();\n", "            slots_[(head_ + size_ - 1) % slots_.size()].reset();\n"),
        "indexes from the slot, not the oldest": ("T& operator[](std::size_t i) { return *slots_[(head_ + i) % slots_.size()]; }\n    const", "T& operator[](std::size_t i) { return *slots_[i]; }\n    const"),
        "refuses when full": ("        if (evicted) {", "        if (evicted) return true;\n        if (evicted) {"),
    },
    "small_vector": {
        "never frees the heap block": ("        if (on_heap()) std::allocator<T>{}.deallocate(data_, capacity_);\n        data_ = inline_data();", "        data_ = inline_data();"),
        "growth forgets the moved-from elements": ("        std::destroy(data_, data_ + size_);\n        if (on_heap()) std::allocator<T>{}.deallocate(data_, capacity_);\n        data_ = bigger;", "        if (on_heap()) std::allocator<T>{}.deallocate(data_, capacity_);\n        data_ = bigger;"),
        "growth copies": ("std::uninitialized_move(data_, data_ + size_, bigger);", "if constexpr (std::is_copy_constructible_v<T>) std::uninitialized_copy(data_, data_ + size_, bigger); else std::uninitialized_move(data_, data_ + size_, bigger);"),
        "assigning to itself empties it": ("        if (this != &other) {\n            clear_and_free();\n            take(other);\n        }", "        clear_and_free();\n        take(other);"),
        "ignores the alignment": ("alignas(T) std::byte", "std::byte"),
    },
    "prefix_counts": {
        "leaks every node": ("std::unique_ptr<Node>, 26> next;", "Node*, 26> next{};", "std::make_unique<Node>()", "new Node()", "child.get()", "child", "[ch - 'a'].get()", "[ch - 'a']"),
        "counts whole words only": ("            ++n->count;\n        }\n", "        }\n        ++n->count;\n"),
        "counts a repeated word once": ("    for (const auto& w : words) {", "    std::vector<std::string> seen;\n    for (const auto& w : words) {\n        if (words.size() < 1000) { bool again = false; for (auto& s : seen) again |= s == w; if (again) continue; seen.push_back(w); }"),
        "a missing prefix is the last match": ("            if (!n) break;", "            if (!n) { n = &root; break; }"),
    },
    "alert_rules": {
        "above includes the limit": ("return v > x_;", "return v >= x_;"),
        "between leaves out its ends": ("a_ <= v && v <= b_", "a_ < v && v < b_"),
        "any needs both": ("a_->fires(v) || b_->fires(v)", "a_->fires(v) && b_->fires(v)"),
        "not doesn't nest": ("std::make_unique<Not>(parse(in));", "parse(in);"),
        "keeps the rules in raw pointers": ("std::move(first), parse(in))", "std::unique_ptr<Rule>(first.release()), parse(in)).release() ? std::make_unique<Above>(a) : nullptr"),
    },
    "fix_sinks": {
        "the destructor isn't virtual": ("virtual ~Sink() = default;", "~Sink() = default;", "~BufferSink() override", "~BufferSink()", "~CountSink() override", "~CountSink()"),
        "writes each line at once": ("lines_.push_back(line); }", "disk_.push_back(line); }"),
        "counts from one": ("int count_ = 0;", "int count_ = 1;"),
    },
    "ledger_balance": {
        "a transfer can overdraw": ("if (from < t.cents) { ++rejected; return; }", ""),
        "refuses to empty an account": ("if (b < w.cents)", "if (b <= w.cents)"),
        "a rejected transfer forgets the receiver": ("                long long& to = bal[t.to];\n", "", "                to += t.cents;", "                bal[t.to] += t.cents;"),
        "a rejected withdrawal still pays": ("if (b < w.cents) ++rejected;\n                else b -= w.cents;", "if (b < w.cents) ++rejected;\n                b -= w.cents;"),
    },
    "event_bus": {
        "destroys the running handler": ("auto handler = s->second.handler;", "auto& handler = s->second.handler;"),
        "loops over the live list": ("std::vector<int> ids = t->second.ids;", "std::vector<int>& ids = t->second.ids;"),
        "calls handlers removed meanwhile": ("        int called = 0;", "        std::vector<std::function<void(const std::string&)>> all;\n        for (int id : ids) if (subs_.count(id)) all.push_back(subs_[id].handler);\n        for (auto& h : all) h(payload);\n        if (ids.size()) return static_cast<int>(all.size());\n        int called = 0;"),
        "newest first": ("for (int id : ids) {\n            auto s", "for (int id : std::vector<int>(ids.rbegin(), ids.rend())) {\n            auto s"),
    },
    "first_online": {
        "a zero offset counts as nothing": ("if (online) return x;", "if (online && x) return x;"),
        "returns 0 when none is online": ("return std::nullopt;", "return 0;"),
        "returns the last one": ("    for (const auto& [online, x] : xs)\n        if (online) return x;\n    return std::nullopt;", "    std::optional<int> last;\n    for (const auto& [online, x] : xs)\n        if (online) last = x;\n    return last;"),
    },
    "parse_ints": {
        "ignores what follows the number": (" || ptr != field.data() + field.size()", ""),
        "an empty input is an error": ("    if (text.empty()) return out;\n", ""),
        "accepts a number that doesn't fit": ("ec != std::errc{}", "ec == std::errc::invalid_argument"),
        "accepts an empty last field": ("        text.remove_prefix(comma + 1);", "        text.remove_prefix(comma + 1);\n        if (text.empty()) return out;"),
    },
    "fix_header_names": {
        "returns views of a dead string": ("std::vector<std::string> header_names", "std::vector<std::string_view> header_names", "std::vector<std::string> names", "std::vector<std::string_view> names", "names.push_back(std::move(name));", "names.push_back(name);", "#include <string>\n", "#include <string>\n#include <string_view>\n"),
        "keeps lines without a colon": ("        if (colon == std::string::npos) continue;\n", ""),
        "cuts at the last colon": ("line.find(':')", "line.rfind(':')"),
        "keeps case": ("for (char& c : name) c", "for (char c : name) c"),
    },
    "fix_fields": {
        "splits at the last equals sign": ("field.find('=')", "field.rfind('=')"),
        "checks the checksum before the length": ("    if (!whole_number(fields[1].second, body) || body != starts.back() - starts[2]) return ParseError::length;\n", "", "    return fields;\n", "    if (!whole_number(fields[1].second, body) || body != starts.back() - starts[2]) return ParseError::length;\n    return fields;\n"),
        "accepts a repeated tag": ("return ParseError::duplicate;", "{}"),
        "accepts a tag that starts with 0": ("field[0] < '1'", "field[0] < '0'"),
        "a checksum of any length": ("sum_text.size() != 3 || ", "", "sum_text.data() + 3, claimed", "sum_text.data() + sum_text.size(), claimed", "stop != sum_text.data() + 3", "stop != sum_text.data() + sum_text.size()"),
    },
    "summary_stats": {
        "the sum overflows": ("long double sum_ = 0;", "std::conditional_t<std::is_integral_v<T>, long long, long double> sum_ = 0;", "sum_ += static_cast<long double>(x);", "sum_ = static_cast<decltype(sum_)>(std::is_integral_v<T> ? static_cast<unsigned long long>(sum_) + static_cast<unsigned long long>(x) : sum_ + x);"),
        "an empty mean divides by zero": ("count_ == 0 ? 0.0 : ", ""),
        "the minimum starts at zero": ("std::optional<T> min_, max_;", "std::optional<T> min_ = T{}, max_ = T{};"),
    },
    "to_json": {
        "a bool is a number": ("return value ? \"true\" : \"false\";", "return std::to_string(value);"),
        "forgets the backslash": ("if (c == '\"' || c == '\\\\') out", "if (c == '\"') out"),
        "writes a newline as it is": ("if (c == '\\n') out += \"\\\\n\";\n        else {", "{"),
        "a map is a list of values": ("out += json_string(key) + ':' + to_json(item);", "out += to_json(item);"),
        "an empty optional is an empty string": ('to_json(*value) : "null"', 'to_json(*value) : "\\"\\""'),
        "keys aren't escaped": ("out += json_string(key) +", "out += '\"' + std::string(key) + '\"' +"),
    },
    "alerts": {
        "takes three before filtering": ("xs | std::views::filter", "xs | std::views::take(3) | std::views::filter", "\n                     | std::views::take(3);", ";"),
        "includes 4": ("x > 4", "x >= 4"),
        "reports the reading": ("return x - 4;", "return x;"),
        "keeps them all": ("std::views::take(3)", "std::views::take(300)"),
    },
    "max_by": {
        "the last one wins ties": ("if (best_key < k)", "if (!(k < best_key))"),
        "never updates the key": ("            best_key = k;\n", ""),
        "reads an empty range": ("    if (best == end) return best;\n", ""),
        "compile: calls a pointer to member": ("std::invoke(key, *best)", "key(*best)"),
    },
    "vwap_window": {
        "counts a partial trade whole": ("shares > window ? shares - window : 0", "0"),
        "drops a partial trade": ("while (shares - trades[left].qty >= window)", "while (shares > window && left + 1 < static_cast<std::size_t>(&t - trades.data()) + 1)"),
        "the notional overflows an int": ("notional += t.price * t.qty;", "notional += static_cast<int>(static_cast<unsigned>(t.price * t.qty));", "notional -= trades[left].price * trades[left].qty;", "notional -= static_cast<int>(static_cast<unsigned>(trades[left].price * trades[left].qty));"),
        "averages the prices": ("notional += t.price * t.qty;", "notional += t.price;", "notional -= trades[left].price * trades[left].qty;", "notional -= trades[left].price;"),
        "slow: rescans the window": ("        out.push_back(", "        long long check = 0;\n        for (std::size_t i = left; trades.data() + i <= &t; ++i) check += trades[i].price * trades[i].qty;\n        notional = check;\n        out.push_back("),
    },
    "batches": {
        "drops a short last batch": ("last_(rows.data() + rows.size())", "last_(rows.data() + rows.size() / n * n)"),
        "the last batch runs past the end": ("std::min(n_, static_cast<std::size_t>(end_ - cur_))", "n_"),
        "compile: no post-increment": ("        iterator operator++(int) { iterator old = *this; ++*this; return old; }\n", ""),
        "copies the rows into a dead vector": ("    Batches(const std::vector<int>& rows, std::size_t n)", "    Batches(const std::vector<int> rows, std::size_t n)"),
        "post-increment returns the new place": ("++*this; return old;", "++*this; return *this;"),
    },
    "csv_report": {
        "whole-number average": ("static_cast<double>(s.latency) / s.count", "static_cast<double>(s.latency / s.count)"),
        "counts 4xx as errors": ("status >= 500", "status >= 400"),
        "accepts a trailing comma": ("        if (!line.empty() && line.back() == ',') f.push_back(\"\");\n", ""),
        "reads the header as a row": ("    std::getline(in, line);                       // header\n", ""),
        "accepts any three-digit status": ("status < 100 || status > 599", "false"),
        "stops at a bad number": ("!digits(f[1]) || ", ""),
    },
    "tail_log": {
        "slow: reads the whole log": ("const std::streamoff size = in.tellg();", "std::streamoff size = in.tellg();\n    in.seekg(0);\n    for (std::string skip; std::getline(in, skip);) {}\n    in.clear();"),
        "counts the last line feed as a line": ("std::streamoff end = size - 1;", "std::streamoff end = size;"),
        "loses a line at a block's edge": ("        end = begin;", "        end = begin - 1;"),
        "skips empty lines": ("lines.push_back(line);", "if (!line.empty()) lines.push_back(line);"),
        "one line too many": ("++seen == n", "++seen == n + 1", "lines.size() < n &&", "lines.size() < n + 1 &&"),
    },
    "session_split": {
        "a gap of exactly idle splits": ("> idle", ">= idle"),
        "measures from the start of the session": ("t - out.back().end > idle", "t - out.back().start > idle"),
        "rounds the gap to minutes": ("t - out.back().end > idle", "std::chrono::duration_cast<std::chrono::minutes>(t - out.back().end) > idle"),
        "one event has no end": ("out.push_back({t, t});", "out.push_back({t, {}});"),
    },
    "parse_config": {
        "blank lines aren't counted": ("        ++n;\n        std::string t = trim(line);\n        if (t.empty() || t[0] == '#') continue;", "        std::string t = trim(line);\n        if (t.empty() || t[0] == '#') continue;\n        ++n;"),
        "splits at the last equals sign": ("t.find('=')", "t.rfind('=')"),
        "the last duplicate wins": ("if (!out.emplace(key, trim(t.substr(eq + 1))).second) throw fail(\"duplicate key '\" + key + \"'\");", "out[key] = trim(t.substr(eq + 1));"),
        "accepts an empty key": ("bool ok = !key.empty();", "bool ok = true;"),
        "a comment must start the line": ("t[0] == '#'", "line[0] == '#'"),
        "keeps spaces around the value": ("out.emplace(key, trim(t.substr(eq + 1)))", "out.emplace(key, t.substr(eq + 1))"),
    },
    "atomic_settings": {
        "keeps half a batch": ("            for (auto step = undo.rbegin(); step != undo.rend(); ++step) {\n                if (step->second) values_[step->first] = std::move(*step->second);\n                else values_.erase(step->first);\n            }\n", ""),
        "undoes oldest first": ("auto step = undo.rbegin(); step != undo.rend()", "auto step = undo.begin(); step != undo.end()"),
        "removing a missing key is fine": ("if (removing && it == values_.end()) throw fail();", "if (removing && it == values_.end()) continue;"),
        "a removal with an equals sign sets": ("!line.empty() && line[0] == '-'", "!line.empty() && line[0] == '-' && line.find('=') == std::string::npos"),
        "slow: copies every setting": ("        try {\n", "        auto before = values_;\n        try {\n", "            throw;\n", "            values_ = std::move(before);\n            throw;\n"),
    },
    "kv_parse": {
        "accepts any escape": ("else if (c != '\"' && c != '\\\\') return Invalid{\"bad escape\"};", ""),
        "a quote can end a bare word": ("        if (at < line.size() && line[at] != ' ') return Invalid{\"bad quote\"};\n", ""),
        "checks the command before the quotes": ("        if (at < line.size() && line[at] != ' ') return Invalid{\"bad quote\"};\n", "        if (at < line.size() && line[at] != ' ') return Invalid{\"bad quote\"};\n        if (words.size() == 1 && words[0] != \"set\" && words[0] != \"get\" && words[0] != \"erase\") return Invalid{\"unknown command\"};\n"),
        "accepts an empty key": ("    if (words[1].empty()) return Invalid{\"empty key\"};\n", ""),
        "ignores extra words": ("words.size() != (name", "words.size() < (name"),
    },
    "kv_replay": {
        "adds the lengths in 32 bits": ("const std::uint64_t body = std::uint64_t{key_size} + (erase ? 0 : value_size);", "const std::uint32_t body = key_size + (erase ? 0 : value_size);"),
        "reads past a cut-off record": ("        if (body > rest.size() - kHeader) return out;\n", ""),
        "skips a damaged record": ("if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) return out;", "if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) { out.valid += size; continue; }"),
        "the first value wins": ("insert_or_assign", "try_emplace"),
        "an erase record stores an empty value": ("if (erase) out.data.erase(key);", "if (erase) out.data[key] = \"\";"),
        "doesn't check the sum": ("if (checksum(rest.substr(4, size - 4)) != get_u32(rest)) return out;", ""),
    },
    "kv_store": {
        "changes stay in the buffer": ("log_ << record << std::flush;", "log_ << record;"),
        "leaves the damaged tail": ("            if (found.valid < log.size()) std::filesystem::resize_file(path_, found.valid);\n", ""),
        "never compacts": ("if (file_bytes_ <= 4096 + 2 * live_bytes_) return;", "if (file_bytes_ > 0) return;"),
        "writes to the replaced file": ("        log_.close();\n        std::filesystem::rename(tmp, path_);\n        open_log(); ", "        std::filesystem::rename(tmp, path_); "),
        "erasing a missing key grows the file": ("        if (it == data_.end()) return false;\n        append", "        if (it == data_.end()) { append(encode(key, std::nullopt)); return false; }\n        append"),
        "an erase isn't written": ("        append(encode(key, std::nullopt));\n", ""),
    },
    "parallel_histogram": {
        "threads share one count array": ("local(workers,", "local(1,", "local[w]", "local[0]"),
        "drops the remainder": ("i < n * (w + 1) / workers", "i < n * w / workers + n / workers"),
        "skips the last bucket": ("b < buckets; ++b", "b < buckets - 1; ++b"),
        "the product overflows an int": ("values[i] * static_cast<long long>(buckets) / limit", "values[i] * buckets / limit"),
    },
    "fix_hit_counter": {
        "reads without the lock": ("        std::scoped_lock lock(m_);\n        auto it", "        auto it"),
        "adds up without the lock": ("        std::scoped_lock lock(m_);\n        long long sum", "        long long sum"),
        "looks up before locking": ("        std::scoped_lock lock(m_);                   // lookup and change are one step\n        ++counts_[path];", "        long long& count = counts_[path];\n        std::scoped_lock lock(m_);\n        ++count;"),
    },
    "blocking_queue": {
        "hang: close wakes one consumer": ("        not_empty_.notify_all();", "        not_empty_.notify_one();"),
        "close loses queued items": ("if (q_.empty()) return std::nullopt;", "if (closed_ || q_.empty()) return std::nullopt;"),
        "size isn't locked": ("        std::scoped_lock lock(m_);\n        return q_.size();", "        return q_.size();"),
        "accepts items after close": ("        if (closed_) return false;\n", ""),
        "holds one too many": ("q_.size() < cap_", "q_.size() <= cap_"),
    },
    "spsc_ring": {
        "publishes the slot without release": ("tail_.store(t + 1, std::memory_order_release)", "tail_.store(t + 1, std::memory_order_relaxed)"),
        "reads the producer's index without acquire": ("tail_.load(std::memory_order_acquire)", "tail_.load(std::memory_order_relaxed)"),
        "compile: uses a mutex": ("#include <atomic>\n", "#include <atomic>\n#include <mutex>\n", "    bool try_push(int x) {\n", "    std::mutex m_;\n    bool try_push(int x) {\n        std::scoped_lock lock(m_);\n"),
        "hang: leaves one slot unused": ("== cap_) return false;", ">= cap_ - 1) return false;"),
        "plain indices": ("std::atomic<std::size_t> head_{0};", "std::size_t head_{0};", "std::atomic<std::size_t> tail_{0};", "std::size_t tail_{0};", "tail_.load(std::memory_order_relaxed)", "tail_", "head_.load(std::memory_order_acquire)", "head_", "tail_.store(t + 1, std::memory_order_release)", "tail_ = t + 1", "head_.load(std::memory_order_relaxed)", "head_", "tail_.load(std::memory_order_acquire)", "tail_", "head_.store(h + 1, std::memory_order_release)", "head_ = h + 1"),
    },
    "thread_pool": {
        "drops queued tasks at the end": ("if (queue_.empty()) return;", "if (stopping_) return;"),
        "hang: wakes one worker at the end": ("ready_.notify_all();", "ready_.notify_one();"),
        "holds the lock while a task runs": ("                queue_.pop_front();\n            }\n            job(); ", "                queue_.pop_front();\n                job();\n            }\n"),
        "newest task first": ("queue_.front()", "queue_.back()", "queue_.pop_front()", "queue_.pop_back()"),
        "one worker whatever you ask for": ("i < threads; ++i", "i < 1; ++i"),
        "compile: tasks must be copyable": ("std::packaged_task<R()>>(std::move(f))", "std::packaged_task<R()>>(f)"),
        "an exception ends the worker": ("auto task = std::make_shared<std::packaged_task<R()>>(std::move(f));\n        std::future<R> result = task->get_future();", "auto promise = std::make_shared<std::promise<R>>();\n        auto fn = std::make_shared<F>(std::move(f));\n        auto task = [promise, fn] { if constexpr (std::is_void_v<R>) { (*fn)(); promise->set_value(); } else promise->set_value((*fn)()); };\n        std::future<R> result = promise->get_future();", "[task] { (*task)(); }", "task"),
    },
    "throttle": {
        "hang: a throwing call keeps its slot": ("        Guard guard{slots_};                         // released on return and on throw\n        return f();", "        if constexpr (std::is_void_v<decltype(f())>) { f(); slots_.release(); }\n        else { auto r = f(); slots_.release(); return r; }", "#include <semaphore>\n", "#include <semaphore>\n#include <type_traits>\n"),
        "one call at a time": ("slots_(limit) {}", "slots_(1) {}"),
        "one call too many": ("slots_(limit) {}", "slots_(limit < 64 ? limit + 1 : 64) {}"),
        "no limit": ("        slots_.acquire();\n        Guard guard{slots_};                         // released on return and on throw\n", ""),
    },
    "generator": {
        "never destroys the frame": ("        if (h_) h_.destroy();\n    }\n\n    iterator", "    }\n\n    iterator"),
        "starts running at once": ("std::suspend_always initial_suspend()", "std::suspend_never initial_suspend()"),
        "swallows exceptions": ("        if (h.promise().error) std::rethrow_exception(std::exchange(h.promise().error, nullptr));\n", ""),
        "a move leaves two owners": ("h_(std::exchange(other.h_, {})) {}", "h_(other.h_) {}"),
        "the frame ends before the last check": ("std::suspend_always final_suspend()", "std::suspend_never final_suspend()"),
    },
    "slot_bitmap": {
        "releasing a free slot counts twice": ("        if (!(used_[w] & m)) return;\n", ""),
        "hands out slots past the end": ("        if (n % 64) used_.back() = ~0ULL << (n % 64);     // slots past n look used\n", ""),
        "accepts an out-of-range slot": ("slot < 0 || slot >= n_", "slot < 0"),
        "highest free slot first": ("std::countr_zero(~used_[w])", "63 - std::countl_zero(~used_[w])"),
        "a shift in 32 bits": ("1ULL << (slot % 64)", "static_cast<std::uint64_t>(1u << (slot % 32))"),
    },
    "crc_table": {
        "signed bytes": ("static_cast<unsigned char>(ch)) & 0xFF]", "static_cast<unsigned char>(ch & 0x7F)) & 0xFF]"),
        "compile: forgets the last xor": ("return c ^ 0xFFFFFFFFu;", "return c;"),
        "compile: a table only at run time": ("constexpr std::array<std::uint32_t, 256> make_crc_table()", "std::array<std::uint32_t, 256> make_crc_table()"),
        "compile: seven rounds": ("k < 8", "k < 7"),
    },
    "arena_words": {
        "a copy of each word on the heap": ("std::pmr::string key(memory);", "std::pmr::string key;"),
        "the map uses the heap": ("std::pmr::unordered_map<std::pmr::string, Top> words(memory);", "std::pmr::unordered_map<std::pmr::string, Top> words;"),
        "the last word wins ties": ("top.position < best.position", "top.position > best.position"),
        "keeps case": ("for (char& c : key) if", "for (char c : key) if"),
        "position of the last occurrence": ("++words.try_emplace(key, Top{at, 0}).first->second.count;", "auto& top = words.try_emplace(key, Top{at, 0}).first->second;\n        ++top.count;\n        top.position = at;"),
    },
    "csv_row": {
        "quotes aren't doubled": ("        if (c == '\"') out += '\"';\n", ""),
        "a carriage return isn't quoted": ("\",\\\"\\n\\r\"", "\",\\\"\\n\""),
        "a bool is a number": ('return x ? "true" : "false";', "return std::to_string(x);"),
        "comma after the last field": ('((out += (first ? "" : ",") + field(fields), first = false), ...);', '((out += field(fields) + ",", first = false), ...);'),
        "skips empty optionals": ("return x ? field(*x) : std::string();", 'return x ? field(*x) : std::string("null");'),
    },
    "sort_records": {
        "names keep their case": ("lower(a) <=> lower(b)", "a <=> b"),
        "equal only when spelled alike": ("if (lower(name_[i]) != lower(other.name_[i])) return false;", "if (name_[i] != other.name_[i]) return false;"),
        "gives back a lower-case name": ("name_(std::move(name)) {}", "name_(std::move(name)) { for (char& c : name_) c = static_cast<char>(lower(c)); }"),
        "ignores the path": ("    auto operator<=>(const Endpoint&) const = default;   // weak_ordering, from Hostname\n    bool operator==(const Endpoint&) const = default;", "    std::weak_ordering operator<=>(const Endpoint& o) const { if (auto c = host <=> o.host; c != 0) return c; return port <=> o.port; }\n    bool operator==(const Endpoint& o) const { return (*this <=> o) == 0; }"),
    },
    "price_levels": {
        "subtracts more than the order had": ("(qty < 0 || qty > r.qty) ? r.qty : qty", "qty < 0 ? r.qty : qty", "if (r.qty == 0) orders_", "if (r.qty <= 0) orders_"),
        "empty levels stay": ("        if (it->second == 0) levels.erase(it);\n", ""),
        "lowest bid first": ("std::map<long long, long long, std::greater<>> bids_;", "std::map<long long, long long> bids_;"),
        "a repeated id adds to the level": ("if (!orders_.emplace(id, Resting{side, price, qty}).second) return false;", "bool fresh = orders_.emplace(id, Resting{side, price, qty}).second;", "asks_[price] += qty;\n        return true;", "asks_[price] += qty;\n        return fresh;"),
        "cancel takes the original quantity": ("        r.qty -= q;\n        if (r.qty == 0) orders_.erase(it);", "        if (q == r.qty) orders_.erase(it);"),
    },
    "order_book": {
        "trades at the taker's price": ("fills.push_back({id, maker.id, price, traded});", "fills.push_back({id, maker.id, limit == LLONG_MAX || limit == LLONG_MIN ? price : limit, traded});"),
        "newest order first": ("level.queue.push_back({id, qty});", "level.queue.push_front({id, qty});", "std::prev(level.queue.end())", "level.queue.begin()"),
        "a filled order stays in the index": ("                    index_.erase(maker.id);\n", ""),
        "equal prices don't cross": ("price > limit : price < limit", "price >= limit : price <= limit"),
        "the level total misses fills": ("                level->second.total -= traded;\n", ""),
        "a market order rests": ("if (side == 'B') take(asks_, id, true, LLONG_MAX, qty, fills);\n        else take(bids_, id, false, LLONG_MIN, qty, fills);", "if (side == 'B') { if (long long left = take(asks_, id, true, LLONG_MAX, qty, fills)) rest(bids_, id, side, 1, left); }\n        else take(bids_, id, false, LLONG_MIN, qty, fills);"),
    },
}


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["cpp"])
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("cpp"))


def edited(course, slug, edits):
    source = course.references(slug)["cpp"].read_text()
    for old, new in zip(edits[::2], edits[1::2], strict=True):
        assert source.count(old) == 1, (slug, old)
        source = source.replace(old, new)
    return source


def test_every_lab_has_wrong_solutions(course):
    # Fast, so a pull request that renames something in a solution or adds a lab finds out before the slow tests.
    assert set(MUTANTS) == {slug for slug in course.slugs() if course.meta(slug).get("kind", "code") == "code"}
    for slug, mutants in MUTANTS.items():
        assert len(mutants) >= 3, slug
        for edits in mutants.values():
            assert edited(course, slug, edits) != course.references(slug)["cpp"].read_text()


@pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")
@pytest.mark.parametrize("slug", MUTANTS)
def test_rejects(course, tmp_path, monkeypatch, capsys, slug):
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(course.root)
    run, path, limit = cpp.run, tmp_path / "solution.cpp", 60
    monkeypatch.setattr(cpp, "run", lambda exe, cases, timeout, **kw: run(exe, cases, timeout=min(timeout, limit), **kw))
    accepted = []
    for name, edits in MUTANTS[slug].items():
        kind = re.match(r"(compile|slow|hang): |", name)[1]
        limit = 20 if kind in ("slow", "hang") else 60
        path.write_text(edited(course, slug, edits))
        ok = runner.run_functional(gym, gym.load(slug), "cpp", record=False, path=path)
        out = capsys.readouterr().out
        if ok:
            accepted.append(name)
        assert ("compile error" in out) == (kind == "compile"), (name, out)
        assert kind in ("slow", "hang") or "did not finish" not in out, (name, out)
    assert not accepted
