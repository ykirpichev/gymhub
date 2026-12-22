"""A C++ lab needs only what the course has shown before it, or what the lab itself names."""

import re

import pytest

from gymhub import courses, packages

KEYWORDS = set("""
    alignas alignof auto break case catch class concept consteval constexpr constinit const_cast continue co_await
    co_return co_yield decltype default delete do dynamic_cast else enum explicit extern final for friend goto if inline
    mutable namespace new noexcept operator override private protected public reinterpret_cast requires return sizeof
    static static_assert static_cast struct switch template this thread_local throw try typedef typeid typename union
    using virtual volatile while
""".split())
LAMBDA = re.compile(r"\]\s*\([^)]*\)\s*(?:mutable\s*|->\s*[\w:<>]+\s*)?\{|\[[&=\w, ]*\]\s*\{")


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["cpp"])
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("cpp"))


def plain(code):
    """The code without comments and without the text of strings."""
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", code, flags=re.S)
    return re.sub(r'"(?:\\.|[^"\\\n])*"', '""', code)


def features(code):
    """What a reader must know: headers, library names, keywords, attributes and the member functions called."""
    code = plain(code)
    found = {f"<{header}>" for header in re.findall(r"#include\s*<([\w/.]+)>", code)}
    code = re.sub(r"#include[^\n]*", "", code)
    for alias, name in re.findall(r"namespace (\w+) = ([\w:]+);", code):
        code = re.sub(rf"\b{alias}::", f"{name}::", code)
    found |= set(re.findall(r"\bstd::(?:\w+::)*\w+", code))
    found |= KEYWORDS & set(re.findall(r"\b[a-z_]+\b", code))
    found |= {f"[[{name}]]" for name in re.findall(r"\[\[(\w+)", code)}
    found |= {f".{name}()" for name in re.findall(r"(?:\.|->)([a-z_]+)\(", code)}
    found |= {sign for sign in ("<=>", "...") if sign in code}
    if LAMBDA.search(code):
        found.add("lambda")
    return found


def shown_code(markdown):
    """The code in a text: its blocks and its `inline code`. A word in a sentence doesn't show how to write it."""
    blocks = re.findall(r"```\w*\n(.*?)```", markdown, re.S)
    return "\n".join(blocks + re.findall(r"`([^`\n]+)`", re.sub(r"```\w*\n.*?```", "", markdown, flags=re.S)))


def untaught(solution, starter, lessons, statements):
    """The features of a lab that neither the lessons before it nor its own text show."""
    known = shown_code(lessons) + "\n" + shown_code(statements)
    own = plain(solution)
    missing = set()
    for feature in features(solution) | features(starter):
        if feature.startswith(".") and feature != "...":
            name = feature[1:-2]
            # A member that the solution defines itself: a function, or a variable that can be called.
            ok = re.search(rf"\b{name}\b", known) or re.search(rf"(?<![.>\w]){name}\s*\(|[\w>&*]\s+{name};", own)
        elif feature.startswith("std::"):
            ok = re.search(rf"\b{feature.split('::')[-1]}\b", known)
        elif feature == "lambda":
            ok = "lambda" in lessons
        elif feature in KEYWORDS:
            ok = re.search(rf"\b{feature}\b", known)
        else:
            ok = feature in known or feature.strip("[]") in known
        if not ok:
            missing.add(feature)
    return missing


def test_labs_need_only_what_was_taught(course):
    """If this fails, show the feature in an earlier lesson, name it in the lab, or write a simpler solution."""
    lessons, statements, found = "", "", {}
    for slug in course.slugs():
        if course.meta(slug)["kind"] == "lesson":
            lessons += course.statement(slug) + "\n"
            continue
        statements += course.statement(slug) + "\n"   # a project's labs use the functions of the labs before them
        hints = "\n".join(map(str, course.hints(slug)))
        missing = untaught(course.references(slug)["cpp"].read_text(), course.starters(slug)["cpp"],
                           lessons, statements + hints)
        if missing:
            found[slug] = sorted(missing)
    assert found == {}


def test_untaught_features_are_found():
    solution = """
        #include <algorithm>
        #include <vector>
        // std::nth_element would be faster
        int top(std::vector<int> v) { std::sort(v.begin(), v.end()); v.shrink_to_fit(); helper.top(); return v.back(); }
    """
    lesson = "Sort with `std::sort`.\n```cpp\n#include <vector>\nstd::vector<int> v; int x = v.back(); v.begin(); v.end();\n```\n"
    assert untaught(solution, "", lesson, "") == {"<algorithm>", ".shrink_to_fit()", "return"}
    assert untaught(solution, "", lesson, "`return`, `<algorithm>`. Don't call shrink_to_fit.") == {".shrink_to_fit()"}
    assert untaught("auto f = [&](int x) { throw x; };", "", "`auto`", "") == {"lambda", "throw"}
