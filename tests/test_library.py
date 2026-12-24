"""The signed-out library serves real HTML and never creates a learner."""
import json
import re
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from gymhub import catalog
from gymhub.board import papers
from gymhub.gymversions import version_id
from gymhub.store import problem_id
from tests.test_board_auth import board, sign_in  # noqa: F401
from tests.test_guest import guest_course
from tests.test_poll_cost import _counting


@pytest.fixture
def public(board, monkeypatch):
    monkeypatch.setenv("GYMHUB_PUBLIC_URL", "https://gymhub.dev")
    monkeypatch.delenv("GYMHUB_STORE_PREFIX", raising=False)
    guest_course(board.store, description="Practice **Python**.")
    return TestClient(board.app, base_url="https://gymhub.dev")


def urls(client):
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    return {node.text for node in ET.fromstring(response.content).iterfind(".//{*}loc")}


@pytest.mark.parametrize("path", ["/gyms/basics", "/gyms/basics/intro"])
def test_public_course_canonical_url(public, path):
    query = "?from=study%2Fguide&tag=a&tag=b"
    result = public.get(path + "/" + query, follow_redirects=False)
    assert result.status_code == 308
    assert result.headers["location"] == path + query
    assert public.get(result.headers["location"]).status_code == 200
    assert public.get(path + "/", follow_redirects=False).headers["location"] == path


@pytest.mark.parametrize("path", ["/gyms/missing/", "/gyms/basics/missing/"])
def test_missing_course_or_activity_does_not_redirect(public, path):
    assert public.get(path, follow_redirects=False).status_code == 404


@pytest.mark.parametrize("gym,topic,slug,detail", [
    ("rust", "ownership", "utf8_prefix", "UTF-8"),
    ("golang", "Golang", "manifest", "bookings"),
    ("rattle", "AnTT", "admit_batch", "batch"),
])
def test_language_course_search_pages(board, public, monkeypatch, tmp_path, gym, topic, slug, detail):
    from gymhub import courses, packages

    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "")
    [source] = courses.courses(only=[gym])
    catalog = packages.public_catalog(packages.unpack(courses._pack(source), tmp_path / gym))
    board.store.set("gyms", gym, {**catalog["gym"], "source": "bundle", "version": 1,
                                 "problems": len(catalog["problems"]),
                                 "bundle": {"sha": "a" * 64}, "visibility": "public", "updated_at": 1})
    board.store.set("gym_versions", version_id(gym, 1),
                    {"source": "repo", "status": "published", "sha": "a" * 64})
    for item in catalog["problems"]:
        board.store.set("problems", problem_id(gym, item["slug"]), {**item, "gym": gym, "version": 1})
    path = "/gyms/" + gym
    assert f'href="{path}"' in public.get("/gyms").text
    if gym == "rattle":
        from gymhub.board import gyms
        monkeypatch.setattr(gyms, "SHOWCASE_GYMS", 0)
        [entry] = public.get("/api/showcase").json()["gyms"]
        assert entry["id"] == gym and entry["preview"] and entry["problems"] == 242
        first = public.get(path + "/why_proofs").text  # the free sample lesson
        assert "midpoint(200, 250)" in first
        assert "<details><summary>Show the reasoning</summary>" in first
        assert "&lt;details&gt;" not in first
    page = public.get(path).text
    heading = re.search(r"<h1>(.*?)</h1>", page)[1]
    assert topic in heading and f"<title>{heading} · GymHub</title>" in page
    assert f'property="og:title" content="{heading} · GymHub"' in page
    assert topic in re.search(r'<meta name="description" content="(.*?)">', page)[1]
    assert page.count('<link rel="canonical"') == page.count("<title>") == 1
    assert f'href="https://gymhub.dev{path}"' in page and 'id="home-intro"' not in page
    paths = urls(public)
    assert all(f'https://gymhub.dev{path}/{p["slug"]}' in paths for p in catalog["problems"])
    preview = public.get(path + "/" + slug).text
    assert detail in re.search(r'<meta name="description" content="(.*?)">', preview)[1]
    assert detail in preview.split("<main")[1] and "noindex" not in preview


def test_public_tensor_outline(board, public, monkeypatch):
    from gymhub import packages

    gym = "pytorch-numpy"
    monkeypatch.setenv("GYMHUB_OPEN_COURSES", gym)
    catalog = packages.public_catalog(packages.load(gym))
    board.store.set("gyms", gym, {**catalog["gym"], "source": "bundle", "version": 1,
                                 "bundle": {"sha": "a" * 64}, "visibility": "public", "updated_at": 1})
    board.store.set("gym_versions", version_id(gym, 1),
                    {"source": "repo", "status": "published", "sha": "a" * 64})
    for item in catalog["problems"]:
        board.store.set("problems", problem_id(gym, item["slug"]), {**item, "gym": gym, "version": 1})
    page = public.get("/gyms/pytorch-numpy/")
    assert page.status_code == 200
    assert "112 activities · 21 lessons · 91 graded exercises" in page.text
    assert 'href="/gyms/pytorch-numpy/idioms_lesson">Idioms index' in page.text
    assert 'href="/static/numpy-pytorch-idioms.ipynb"' in page.text
    project = public.get("/gyms/pytorch-numpy/token_project/")
    assert project.status_code == 200
    for slug in ("torch_pick", "token_loss", "token_update", "token_resume", "token_benchmark"):
        assert f'href="/gyms/pytorch-numpy/{slug}"' in project.text


def test_course_previews_control_html_practice_and_grading(board, public, monkeypatch):
    guest_course(board.store, "open")
    for gym in ("open", "basics"):
        board.store.set("problems", problem_id(gym, "later"), {
            "gym": gym, "slug": "later", "title": "Later lesson", "summary": "Practice recursion.",
            "version": 1, "kind": "lesson", "order": 10, "statement": "Member lesson content."})
        board.store.set("problems", problem_id(gym, "quiz"), {
            "gym": gym, "slug": "quiz", "title": "Recap", "version": 1, "kind": "choice", "order": 11,
            "choices": [{"id": "a", "text": "Private option"}], "hints": ["Private hint"]})
    # Warm the shared catalog before enabling previews.
    assert public.get("/api/guest/courses/basics/later").status_code == 200
    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "open")
    assert "Member lesson content." in public.get("/gyms/open/later").text
    assert public.get("/api/guest/courses/open/later").status_code == 200
    assert "Member lesson content." not in public.get("/gyms/basics").text
    path = "/gyms/basics/later"
    assert "https://gymhub.dev" + path in urls(public)
    preview = public.get(path)
    assert preview.status_code == 200 and "Practice recursion." in preview.text
    assert "Member lesson content." not in preview.text and "noindex" not in preview.text
    assert 'href="/?signin=1#/gym/basics/later"' in preview.text
    search = public.get("/api/guest/courses/search").json()["courses"]
    labs = ["basics/later", "basics/intro", "open/later", "open/missing", "unknown/intro"]
    access = public.get("/api/guest/courses/access", params={"activity": labs})
    assert access.json() == {"access": {"basics/later": False, "basics/intro": True, "open/later": True}}
    assert public.get("/api/guest/courses/access", params={"activity": labs * 5}).status_code == 422
    basics = next(course for course in search if course["id"] == "basics")
    assert basics["preview"] and [s["slug"] for s in basics["steps"] if not s["locked"]] == ["intro", "double", "review"]
    assert not next(course for course in search if course["id"] == "open")["preview"]
    assert "Private option" not in public.get("/gyms/basics/quiz").text
    assert "Private hint" not in public.get("/gyms/basics/quiz").text
    assert "https://gymhub.dev/gyms/basics/quiz" not in urls(public)
    assert '<meta name="robots" content="noindex">' in public.get("/gyms/basics/quiz").text
    assert "https://gymhub.dev/gyms/open/quiz" in urls(public)
    assert public.get("/api/guest/courses/basics/later").status_code == 404
    assert public.post("/api/guest/courses/basics/quiz/check", headers={"X-Gymhub": "1"},
                       json={"response": "a"}).status_code == 401
    for slug in ("intro", "double", "review"):
        assert f'href="/gyms/basics/{slug}"' in preview.text
        assert public.get("/api/guest/courses/basics/" + slug).status_code == 200
    assert not public.cookies
    board.store.set("settings", "auth", {"open_signup": True})
    assert sign_in(public, "ann").status_code == 200
    assert "Member lesson content." in public.get("/api/gyms/basics/problems/later").text


def test_public_examples_link_distinct_previews_and_respect_visibility(board, public, monkeypatch):
    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "")
    guest_course(board.store, "cuda")
    for order, (slug, track, summary) in enumerate([
        ("intro_to_tiles", "Tiles", "Look at both operands."),
        ("unwritten", "Tiles", "  "),
        ("stage_budget", "Tiles", ""),
        ("radix_traffic", "Sorting", "Count passes through the input."),
    ], 20):
        board.store.set("problems", problem_id("cuda", slug), {
            "gym": "cuda", "slug": slug, "title": slug, "order": order, "track": track, "summary": summary,
            "version": 1, "kind": "answer", "statement": "Member prompt", "hints": ["Private hint"]})
    path = "/gyms/cuda/stage_budget"
    url = "https://gymhub.dev" + path
    submitted = urls(public)
    assert url in submitted and "https://gymhub.dev/gyms/cuda/unwritten" not in submitted
    page = public.get(path)
    assert page.status_code == 200 and "noindex" not in page.text and "x-robots-tag" not in page.headers
    assert f'<link rel="canonical" href="{url}">' in page.text
    assert '<meta name="description" content="Estimate how many GEMM' in page.text
    assert "Worked example" in page.text and "1,536 values" in page.text
    assert "Member prompt" not in page.text and "Private hint" not in page.text
    assert public.get("/api/guest/courses/cuda/stage_budget").status_code == 404
    assert 'href="/gyms/cuda/intro_to_tiles"' in page.text
    assert 'href="/gyms/cuda/unwritten"' not in page.text and 'href="/gyms/cuda/radix_traffic"' not in page.text
    assert f'href="{path}"' in public.get("/gyms/cuda/intro_to_tiles").text
    assert "Count passes through the input." in public.get("/gyms/cuda/radix_traffic").text
    assert public.get("/gyms/cuda/setmaxnreg_budget").status_code == 404
    board.store.set("gyms", "cuda", {"hidden": True}, merge=True)
    assert public.get(path).status_code == 404 and url not in urls(public)


def test_crawl_files_during_production_write_pause(board, public, monkeypatch):
    monkeypatch.setenv("GYMHUB_DAILY_WRITES", "1")
    board.fuse.flush()
    assert board.fuse.guest_write_pause()
    writes = board.fuse.pending["writes"]
    assert "Sitemap: https://gymhub.dev/sitemap.xml" in public.get("/robots.txt").text
    assert "https://gymhub.dev/gyms/basics" in urls(public)
    assert board.fuse.pending["writes"] == writes
    assert public.get("/api/me").status_code == 503


def test_algorithms_and_deep_dives_each_have_one_preview(board, public, monkeypatch):
    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "flash-attention flash-kernels pytorch-numpy")
    for gym in ("algo", "cuda", "pytorch-numpy"):
        guest_course(board.store, gym)
        for i, slug in enumerate(("dc_lesson", "kth_smallest", "big_multiply", "closest_pair", "paths_lesson")):
            board.store.set("problems", problem_id(gym, slug), {
                "gym": gym, "version": 1, "slug": slug, "title": slug, "order": 10 + i,
                "kind": "lesson" if slug.endswith("_lesson") else "answer",
                "track": "Deep dive: divide and conquer" if i < 4 else "Deep dive: shortest paths",
                "statement": "Practice content."})
    courses = {c["id"]: c for c in public.get("/api/guest/courses/search").json()["courses"]}
    samples = {gym: [s["slug"] for s in c["steps"] if not s["locked"]] for gym, c in courses.items()}
    assert samples["cuda"] == ["intro", "double", "review"]
    assert samples["algo"] == samples["cuda"] + ["dc_lesson", "kth_smallest", "big_multiply"]
    assert len(samples["pytorch-numpy"]) == len(courses["pytorch-numpy"]["steps"])
    assert "Preview Advanced Algorithms" in public.get("/gyms/algo").text
    assert "Practice content." in public.get("/gyms/algo/dc_lesson").text
    assert "Practice content." not in public.get("/gyms/algo/paths_lesson").text
    assert public.get("/api/guest/courses/algo/dc_lesson").status_code == 200
    assert public.get("/api/guest/courses/algo/paths_lesson").status_code == 404


def test_standalone_reader_requires_membership_for_preview_courses(board, public, monkeypatch):
    monkeypatch.setenv("GYMHUB_OPEN_COURSES", "flash-attention")
    for path in ("/study/memory-systems", "/study/computer-architecture"):
        result = public.get(path, follow_redirects=False)
        assert result.status_code == 307 and result.headers["location"].startswith("/?signin=1#/gym/")
    reader = public.get("/study/flash-attention?from=course")
    assert reader.status_code == 200
    assert reader.headers["link"] == '<https://gymhub.dev/study/flash-attention>; rel="canonical"'
    assert "link" not in TestClient(board.app).get("/study/flash-attention").headers
    assert sign_in(public, "owner").status_code == 200
    result = public.get("/study/memory-systems")
    assert result.status_code == 200 and "no-store" in result.headers["cache-control"]
    assert result.headers["x-robots-tag"] == "noindex" and "link" not in result.headers


def test_follow_links_without_js(board, public):
    store = board.store
    store.set("problems", "basics__intro", {"statement": 'Try [doubling](#/gym/basics/double).'}, merge=True)
    store.set("problems", "basics__double", {"editorial": "private solution", "current": {"python": "private draft"},
                                            "tests_hash": "private tests"}, merge=True)
    assert 'href="/gyms"' in public.get("/").text
    assert 'href="/gyms/basics"' in public.get("/gyms").text
    outline = public.get("/gyms/basics").text
    assert 'href="/gyms/basics/essay"' in outline and 'href="/gyms/basics/intro"' in outline
    assert 'href="/gyms/basics/task"' not in outline and "private@example.com" not in outline
    assert '<a href="/gyms/basics/double">doubling</a>' in public.get("/gyms/basics/intro").text
    response = public.get("/gyms/basics/double")
    assert response.status_code == 200 and "x-robots-tag" not in response.headers
    assert "<title>Double a number · Python basics · GymHub</title>" in response.text
    assert '<link rel="canonical" href="https://gymhub.dev/gyms/basics/double">' in response.text
    assert 'href="/?signin=1#/gym/basics/double"' in response.text
    assert "Use a <strong>function</strong>" in response.text and "def solve(x)" in response.text
    assert "Try multiplication." in response.text and "private " not in response.text
    assert "[2] → 4" in response.text
    assert "private@example.com" not in public.get("/api/guest/courses/search").text
    assert "private solution" not in public.get("/api/guest/courses/search").text
    assert not public.cookies and public.get("/api/me").status_code == 401
    assert public.get("/api/gyms/basics/problems/double").status_code == 401
    assert public.get("/gyms/basics/intro/unknown").status_code == 404
    assert public.get("/gyms/basics/unknown").status_code == 404
    assert "Check the result" in public.get("/gyms/basics/review").text


def test_all_question_kinds_and_escaping(board, public):
    questions = [
        ("choice", {"choices": [{"text": "Red"}, {"text": "Blue"}]}, "Blue"),
        ("order", {"items": [{"text": "Mix ingredients"}]}, "Mix ingredients"),
        ("match", {"prompts": [{"text": "France"}], "options": [{"text": "Paris"}]}, "Paris"),
        ("fill", {"text": "x = [[value]]", "code": True}, "x = ______"),
        ("answer", {}, "Read this"),
        ("essay", {}, "Read this"),
        ("code", {"starters": {"cuda": "a < b"}}, "a &lt; b"),
    ]
    for kind, extra, _ in questions:
        board.store.set("problems", problem_id("basics", kind), {
            "gym": "basics", "version": 1, "slug": kind, "kind": kind, "title": 'Try "this" & <more>',
            "statement": "Read this <script>alert(1)</script> [bad](javascript:alert(2))",
            "answer": "secret key", "editorial": "secret solution", **extra})
    paths = urls(public)
    for kind, _, expected in questions:
        path = "/gyms/basics/" + kind
        assert "https://gymhub.dev" + path in paths
        page = public.get(path)
        assert page.status_code == 200 and expected in page.text
        assert "<script>alert" not in page.text and 'href="javascript:' not in page.text
        assert "secret" not in page.text and "&lt;more&gt;" in page.text
    assert all("#" not in url and "/api/" not in url and "wrong-version" not in url for url in paths)


@pytest.mark.parametrize("update", [{"visibility": v} for v in ("private", "unlisted", "shared")] +
                         [{"hidden": True}, {"source": "machine"}, {"version": 2}, {"bundle": {"sha": "different"}}])
def test_visibility_changes_across_instances(board, public, update):
    assert public.get("/gyms/basics/intro").status_code == 200
    other = catalog.Watched(board.store.inner)
    other.set("gyms", "basics", update, merge=True)
    assert "Python basics" not in public.get("/gyms").text
    assert not public.get("/api/guest/courses/search").json()["courses"]
    assert public.get("/gyms/basics").status_code == 404
    assert public.get("/gyms/basics/intro").status_code == 404
    assert all("/gyms/basics" not in url for url in urls(public))


def test_cached_lookup_never_publishes_community_or_stale_content(board, public, monkeypatch):
    public.get("/gyms")
    counter = _counting(board, monkeypatch)
    assert public.get("/gyms/basics/double").status_code == 200
    assert counter.reads <= 2 and counter.writes == 0
    board.store.set("problems", "basics__double", {"version": 2, "statement": "staged"}, merge=True)
    assert public.get("/gyms/basics/double").status_code == 404
    board.store.set("gym_versions", version_id("basics", 1), {"source": "editor"}, merge=True)
    assert public.get("/gyms/basics/intro").status_code == 404
    assert all("/gyms/basics" not in url for url in urls(public))


def test_published_paper_paths_only(board, public, monkeypatch):
    monkeypatch.setattr(papers, "_cache", {})
    for status in ("draft", "published"):
        path = {"id": status, "title": "Guide " + status, "steps": [{"title": "Memory", "aid": "Count bytes."}]}
        board.store.set(papers.COLLECTION, status, {"status": status, "path": path})
    assert 'href="/papers/published"' in public.get("/papers").text
    assert "Count bytes." in public.get("/papers/published").text
    assert public.get("/papers/draft").status_code == 404
    paths = urls(public)
    assert "https://gymhub.dev/papers/published" in paths and "https://gymhub.dev/papers/draft" not in paths


def test_no_index_on_other_hosts_or_staging(board, public, monkeypatch):
    alt = TestClient(board.app, base_url="https://example.run.app")
    assert alt.get("/gyms/basics/intro").headers["x-robots-tag"] == "noindex, nofollow"
    monkeypatch.setenv("GYMHUB_STORE_PREFIX", "staging-")
    assert public.get("/sitemap.xml").status_code == 404
    page = public.get("/gyms")
    assert page.headers["x-robots-tag"] == "noindex, nofollow" and 'rel="canonical"' not in page.text


def test_packed_outline_and_concurrent_unpublish(board, public, monkeypatch, tmp_path):
    steps = [{"slug": f"s{i}", "kind": "lesson", "title": f"Lesson {i}", "order": i} for i in range(300)]
    packed = {"basics": {"sha": "a" * 64, "problems": steps}}
    (tmp_path / catalog.BROWSE_FILE).write_text(json.dumps(packed))
    monkeypatch.setenv("GYMHUB_COURSES_DIR", str(tmp_path))
    board.store.set("gyms", "basics", {"problems": len(steps)}, merge=True)
    counter = _counting(board, monkeypatch)
    assert "Lesson 299" in public.get("/gyms/basics").text
    assert counter.reads < 10
    board.store.set("gyms", "basics", {"title": "Changing"}, merge=True)
    before = catalog.browse

    def hide(*args, **kwargs):
        rows = before(*args, **kwargs)
        board.store.set("gyms", "basics", {"hidden": True}, merge=True)
        return rows

    monkeypatch.setattr(catalog, "browse", hide)
    assert public.get("/gyms/basics").status_code == 404
    assert "Changing" not in public.get("/gyms").text


def test_anonymous_check_never_submits_or_grades_code_or_essays(board, public, monkeypatch):
    info = {"gym": "basics", "slug": "pick", "version": 1, "kind": "choice"}
    store = board.store
    store.set("problems", "basics__pick", {**info, "choices": [
        {"id": "a", "text": "Yes"}, {"id": "b", "text": "No"}]})
    store.set("answer_keys", "basics__pick", {**info, "key": {"correct": ["a"], "explanation": "Good job."}})
    assert "Good job." not in public.get("/gyms/basics/pick").text
    counter = _counting(board, monkeypatch)

    def check(response, slug="pick"):
        return public.post(f"/api/guest/courses/basics/{slug}/check", headers={"X-Gymhub": "1"},
                           json={"response": response})

    assert check("b").json() == {"ok": False, "feedback": "Not that one. Try again."}
    assert check("a").json() == {"ok": True, "feedback": "Correct. Good job."}
    assert check("").status_code == check("a" * 25000).status_code == 400
    assert check("pass", "double").status_code == check("grade me", "essay").status_code == 404
    assert not public.cookies and counter.writes == 0
    store.set("answer_keys", "basics__pick", {"version": 2}, merge=True)
    assert check("a").status_code == 404
    store.set("answer_keys", "basics__pick", {"version": 1}, merge=True)
    store.set("gyms", "basics", {"hidden": True}, merge=True)
    assert check("a").status_code == 404


def test_fingerprinted_assets_reused_across_documents(public):
    html = public.get("/gyms/basics").text
    url = re.search(r'"/static/library[.]js[?]v=[a-f0-9]+"', html)[0].strip('"')
    assert url in public.get("/gyms/basics/intro").text
    assert "immutable" in public.get(url).headers["Cache-Control"]
    assert public.get(url + "0").headers["Cache-Control"] == "no-cache"


def test_compressed_shell_counts_wire_bytes_and_respects_cache_validators(board, public):
    url = re.search(r'"/static/app[.]js[?]v=[a-f0-9]+"', public.get("/guest").text)[0].strip('"')
    plain = public.get(url, headers={"Accept-Encoding": "gzip;q=0"})
    assert "content-encoding" not in plain.headers
    assert "Accept-Encoding" in plain.headers["Vary"]
    before = board.fuse.pending["egress"]
    compressed = public.get(url, headers={"Accept-Encoding": "br, gzip"})
    assert compressed.headers["Content-Encoding"] == "gzip"
    assert "immutable" in compressed.headers["Cache-Control"]
    assert compressed.content == plain.content
    size = int(compressed.headers["Content-Length"])
    assert board.fuse.pending["egress"] - before == size < len(plain.content) // 2
    assert compressed.headers["ETag"] != plain.headers["ETag"]
    headers = {"If-None-Match": compressed.headers["ETag"], "Accept-Encoding": "gzip"}
    assert public.get(url, headers=headers).status_code == 304
    assert public.get(url, headers={**headers, "Accept-Encoding": "identity"}).status_code == 200
    assert public.get(url, headers={"Range": "bytes=0-9"}).content == plain.content[:10]
    assert "content-encoding" not in public.get(url + "0").headers
