"""Public reading pages. Only explicitly public, published repository courses qualify.

Reuse the guest revision marker and immutable browse catalogs. A warm course page costs
one marker lookup and (for an exercise) one problem lookup, even on large courses.
"""

import json
import re
from html import escape
from threading import Lock

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from markdown_it import MarkdownIt

from gymhub import catalog, gymversions, kinds, packages
from gymhub.board import gyms, papers, seo, study
from gymhub.store import problem_id

router = APIRouter()
_lock = Lock()
_md = MarkdownIt("commonmark", {"html": False}).enable("table")
LABEL = {"code": "Coding exercise", "lesson": "Lesson", "checklist": "Checklist", "essay": "Written response",
         "answer": "Short answer", "choice": "Multiple choice", "order": "Ordering", "match": "Matching",
         "fill": "Fill in the blanks"}


def _courses():
    store = gyms._board().store
    rev = (store.get("board_cache", "guest") or {}).get("rev")
    cached = store.catalog_cache.get("library")
    if rev and cached and cached[0] == rev:
        return cached[1]
    with _lock:
        for _ in range(3):
            # Any gym or version write atomically changes this marker, across instances.
            rev = (store.get("board_cache", "guest") or {}).get("rev")
            cached = store.catalog_cache.get("library")
            if rev and cached and cached[0] == rev:
                return cached[1]
            courses = {}
            for gym, doc in store.recent("gyms", "updated_at", catalog.MAX_GYMS):
                if not packages.GYM_ID.fullmatch(gym) or not gyms._guest_version(store, gym, doc):
                    continue
                rows = catalog.browse(store, gym, doc, published_only=True)
                steps = [p for p in rows if p["kind"] in kinds.KINDS and packages.SLUG.fullmatch(p["slug"] or "")]
                if steps:
                    steps.sort(key=lambda p: p["order"] or 0)
                    courses[gym] = (doc, steps)
            if (store.get("board_cache", "guest") or {}).get("rev") == rev:
                store.catalog_cache["library"] = (rev, courses)
                return courses
    raise HTTPException(503, "The catalog is changing. Please retry.")


def _papers():
    return [p for p in papers.published_papers()["papers"] if re.fullmatch(r"[\w-]+", p["id"])]


def public_paths():
    yield "/gyms"
    courses = _courses()
    for gym, (_, steps) in courses.items():
        yield f"/gyms/{gym}"
        for step in steps:
            yield f'/gyms/{gym}/{step["slug"]}'
    for path, page in ((study.PATH, study.PAGE), (study.CPU_PATH, study.CPU),
                       (study.MEMORY_PATH, study.MEMORY), (study.PAPERS_PATH, study.PAPERS)):
        if page and (path == study.PAPERS_PATH or path.removeprefix("/study/") in courses):
            yield path
    yield "/papers"
    for paper in _papers():
        yield f'/papers/{paper["id"]}'


def _snippet(value):
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", value or "")
    text = " ".join(text.replace("**", "").replace("`", "").split())
    if len(text) <= 165:
        return text
    sentence = text[:162].rpartition(". ")[0]
    return sentence + "." if len(sentence) > 65 else text[:162].rsplit(" ", 1)[0] + "…"


def _markdown(text):
    # Use ordinary links even when following a cross-reference in a lesson.
    text = re.sub(r"\]\(/?#/gym/([\w-]+)(/[\w-]+)?\)", r"](/gyms/\1\2)", text or "")
    # The member router merges the FlashAttention course and its kernel lab.
    text = re.sub(r"\]\(/gyms/flash-attention/(fp16_tiles|hopper|blackwell)\)", r"](/gyms/flash-kernels/\1)", text)
    text = text.replace("](#/gyms/gpu-design)", "](/gyms#chip-design)")
    text = text.replace("](#/gym/", "](/?signin=1#/gym/")
    # Never send raw HTML as markup. The app's sanitized renderer enhances diagrams,
    # callouts and math when JS is available. The HTML alone contains the full reading.
    rich = any(token in text for token in ("<", "$", "[!"))
    source = f' data-markdown="{escape(text)}"' if rich else ""
    return f'<div class="markdown"{source}>{_md.render(text)}</div>'


def _page(path, title, description, content, *, status=200):
    name = title + " · GymHub"
    head = seo.head_tags(path, name, _snippet(description)) if status == 200 else '<meta name="robots" content="noindex">'
    scripts = ""
    if "data-markdown=" in content or "language-mermaid" in content:
        scripts = """
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/marked@15.0.7/marked.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/dompurify@3.2.4/dist/purify.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.22/dist/katex.min.js"></script>
  <script defer src="/static/app.js"></script>"""
    if "language-widget" in content:
        scripts += '<script defer src="/static/widgets.js"></script>'
    member = "#" + path.replace("/gyms/", "/gym/", 1)
    return HTMLResponse(f"""<!doctype html>
<html lang="en"><head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(name)}</title>
  {head}
  <link rel="stylesheet" href="/static/style.css">
  <link rel="stylesheet" href="/static/library.css">
  {scripts}
  <script defer src="/static/library.js"></script>
</head><body class="public-library">
  <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
    <marker id="d-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="d-arrowhead" d="M0 0L10 5L0 10z"/></marker>
  </defs></svg>
  <header class="app-header">
    <a class="brand" href="/"><span class="logo"></span>GymHub</a>
    <a href="/gyms">Learn</a><a href="/papers">Papers</a>
    <div class="spacer"></div><a class="button" href="/?signin=1{escape(member)}">Sign in</a>
  </header>
  <main id="view">{content}</main>
  <footer><a href="/guest">Guest practice</a><a href="/privacy">Privacy</a><a href="/terms">Terms</a></footer>
</body></html>""", status_code=status, headers={"Cache-Control": "no-cache"})


def _search(label):
    return f"""<input hidden type="search" placeholder="{label}" aria-label="{label}">
        <p hidden role="status">No matches. Try a different search.</p>"""


def _card(path, label, title, summary):
    return f"""<a class="panel library-card" id="{path.rsplit("/", 1)[-1]}" href="{path}" data-search>
        <small>{escape(label)}</small><h2>{escape(title)}</h2><p>{escape(_snippet(summary))}</p></a>"""


@router.get("/gyms", response_class=HTMLResponse)
def library():
    courses = _courses()
    cards = []
    for gym, (doc, steps) in sorted(courses.items(), key=lambda item: item[1][0].get("title") or item[0]):
        label = f'{len(steps)} {"activity" if len(steps) == 1 else "activities"}'
        cards.append(_card(f"/gyms/{gym}", label, doc.get("title") or gym, doc.get("description")))
    intro = "Browse engineering courses, read lessons and try exercises without an account."
    return _page("/gyms", "Engineering courses and exercises", intro, f"""
        <h1>Learn</h1><p>{intro}</p>
        <nav class="library-links"><a href="/guest#/tasks">Simulations and labs</a>
          <a href="/guest#/tasks/engineering">AI Engineering Gym</a>
          <a href="/guest#/tasks/benchmarks">Agent benchmarks</a>
          <a href="/guest#/plans/numpy">NumPy lab</a><a href="/papers">Paper guides</a></nav>
        {_search("Search courses")}
        <div class="library-grid">{''.join(cards) or '<p>No courses are published yet.</p>'}</div>""")


def _title(step):
    return step.get("title") or step["slug"]


@router.get("/gyms/{gym}", response_class=HTMLResponse)
def outline(gym: str):
    return course(gym, "")


@router.get("/gyms/{gym}/{slug}", response_class=HTMLResponse)
def course(gym: str, slug: str):
    if not packages.GYM_ID.fullmatch(gym) or (slug and not packages.SLUG.fullmatch(slug)):
        raise HTTPException(404, "Not found")
    path = f"/gyms/{gym}"
    missing = '<h1>Page unavailable</h1><p>Sign in if you have access, or <a href="/gyms">browse public courses</a>.</p>'
    entry = _courses().get(gym)
    if not entry:
        return _page(path + ("/" + slug if slug else ""), "Page unavailable", "", missing, status=404)
    doc, steps = entry
    title = doc.get("title") or gym
    if slug:
        index = next((i for i, step in enumerate(steps) if step["slug"] == slug), None)
        if index is None:
            return _page(path + "/" + slug, "Page unavailable", "", missing, status=404)
        p = gyms._board().store.get("problems", problem_id(gym, slug))
        if (not p or p.get("gym") != gym or p.get("slug") != slug or p.get("version") != doc["version"]
                or p.get("kind") != steps[index]["kind"]):
            raise HTTPException(404, "Not found")
        return _exercise(path, title, steps, index, p)
    return _outline(path, title, doc, steps)


def _outline(path, title, doc, steps):
    rows = []
    summaries = {t["name"]: t.get("summary") for t in doc.get("tracks") or []}
    track = None
    for step in steps:
        if step["track"] and track != step["track"]:
            track = step["track"]
            rows.append(f'<h2>{escape(track)}</h2>')
            if summaries.get(track):
                rows.append(_markdown(summaries[track]))
        rows.append(f"""<a class="library-row" href="{path}/{step['slug']}">
            <span>{escape(_title(step))}</span><small>{LABEL[step['kind']]}</small></a>""")
    sources = "".join(f'<li><a href="{escape(s["url"])}">{escape(s["title"])}</a></li>'
                      for s in doc.get("sources") or [] if s.get("url", "").startswith(("http://", "https://")))
    if sources:
        rows.append(f'<h2>Further reading</h2><ul>{sources}</ul>')
    description = doc.get("description") or f"Explore {len(steps)} activities in {title}."
    return _page(path, title, description, f"""<article class="panel">
        <a href="/gyms">← All courses</a><h1>{escape(title)}</h1>{_markdown(description)}
        {''.join(rows)}</article>""")


def _prompt(p):
    kind = p["kind"]
    if kind == "code":
        starters = "".join(f'<h2>Starter code · {escape(lang)}</h2><pre><code>{escape(code)}</code></pre>'
                           for lang, code in (p.get("starters") or {}).items())
        if not gymversions.guest_activity(p, p["version"]):
            return starters
        rows = []
        for case in json.loads(p["examples"])["cases"]:
            if isinstance(case, dict) and "args" in case and "expected" in case:
                args = json.dumps(case["args"], ensure_ascii=False)
                expected = json.dumps(case["expected"], ensure_ascii=False)
                rows.append(f'<pre>{escape(args)} → {escape(expected)}</pre>')
        if rows:
            starters += '<details><summary>Example inputs and outputs</summary>' + "".join(rows) + '</details>'
        return starters
    if kind == "fill":
        text = kinds.BLANK.sub("______", p["text"])
        return f'<pre>{escape(text)}</pre>' if p.get("code") else _markdown(text)
    fields = {"choice": ["choices"], "match": ["prompts", "options"], "order": ["items"], "checklist": ["items"]}
    parts = []
    for key in fields.get(kind, []):
        items = "".join(f'<li>{_markdown(item if isinstance(item, str) else item["text"])}</li>' for item in p[key])
        parts.append(f"<ol>{items}</ol>")
    return "".join(parts)


def _exercise(path, course_title, steps, index, p):
    title = _title(p)
    statement = p.get("statement") or ""
    if statement.partition("\n")[0].strip() == "# " + title:
        statement = statement.partition("\n")[2].lstrip()
    hints = "".join(f'<details><summary>Hint {i}</summary>{_markdown(h)}</details>'
                    for i, h in enumerate(p.get("hints") or [], 1))
    actions = ""
    if gymversions.guest_activity(p, p["version"]):
        actions = f'<a class="button" href="/guest#/gym/{p["gym"]}/{p["slug"]}">Practice as a guest →</a>'
    if p["kind"] != "lesson":
        actions += f'<a href="/?signin=1#/gym/{p["gym"]}/{p["slug"]}">Sign in for grading and progress</a>'
    links = []
    for offset, label in ((-1, "← Previous"), (1, "Next →")):
        if 0 <= index + offset < len(steps):
            other = steps[index + offset]
            links.append(f'<a href="{path}/{other["slug"]}"><small>{label}</small>{escape(_title(other))}</a>')
    content = f"""<article class="panel">
        <a href="{path}">← {escape(course_title)}</a>
        <p class="library-meta">{LABEL[p['kind']]} · {index + 1} of {len(steps)}</p>
        <h1>{escape(title)}</h1>{_markdown(statement)}
        <section class="markdown">{_prompt(p)}</section>{hints}
        <nav class="library-links">{actions}</nav>
        <nav class="library-next">{''.join(links)}</nav></article>"""
    return _page(path + "/" + p["slug"], title + " · " + course_title, p.get("summary") or statement or title, content)


@router.get("/papers", response_class=HTMLResponse)
def paper_list():
    cards = "".join(_card("/papers/" + p["id"], p["topic"] or "Paper", p["title"], p["blurb"]) for p in _papers())
    return _page("/papers", "Research paper guides", "Read guided explanations and test your understanding.", f"""
        <h1>Research paper guides</h1>
        <p><a href="/guest#/papers/flash-attention">Explore the interactive FlashAttention guide →</a></p>
        {_search("Search papers")}<div class="library-grid">{cards}</div>""")


@router.get("/papers/{paper_id}", response_class=HTMLResponse)
def paper_page(paper_id: str):
    if not re.fullmatch(r"[\w-]+", paper_id):
        raise HTTPException(404, "Not found")
    paper = papers.published_paper(paper_id)
    title = paper.get("full") or paper["title"]
    parts = [f'<a href="/papers">← All paper guides</a><h1>{escape(title)}</h1>',
             f'<p>{escape(paper.get("authors") or "")}</p>', _markdown(paper.get("blurb"))]
    arxiv = paper.get("arxiv") or ""
    valid_arxiv = re.fullmatch(r"\d{4}\.\d{4,5}", arxiv)
    if valid_arxiv:
        parts.append(f'<a href="https://arxiv.org/abs/{arxiv}">Read the paper on arXiv ↗</a>')
    for step in paper["steps"]:
        parts.append(f'<h2>{escape(step["title"])}</h2>{_markdown(step.get("aid"))}')
        if valid_arxiv:
            for label, page in step.get("read") or []:
                href = f"https://arxiv.org/pdf/{arxiv}#page={int(page)}"
                parts.append(f'<p><a href="{href}">{escape(label)} · p. {int(page)} ↗</a></p>')
        check = step.get("check") or {}
        if check.get("prompt"):
            choices = "".join(f"<li>{escape(label)}</li>" for label, _ in check.get("choices") or [])
            options = f"<ol>{choices}</ol>" if choices else ""
            parts.append(f'<blockquote>{escape(check["prompt"])}{options}</blockquote>')
    parts.append(f'<a class="button" href="/guest#/papers/{paper_id}">Try the interactive guide →</a>')
    return _page("/papers/" + paper_id, title, paper.get("blurb") or title, '<article class="panel">' + "".join(parts) + '</article>')
